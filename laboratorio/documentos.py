"""Mide TF-IDF y BM25 con colecciones públicas que traen las respuestas correctas."""

import argparse
import csv
import io
import json
import subprocess
import tarfile
from collections import namedtuple
from dataclasses import dataclass
from math import log2
from pathlib import Path
from statistics import fmean, median
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

from laboratorio.corpus import externo, verificar

CABECERA = ("query_id,rank,doc_id,score,elapsed_ns,visited,matched,"
            "build_ns,index_bytes,documents,terms,postings").split(",")
GITHUB = "https://raw.githubusercontent.com"
MESSIRVE = ("https://huggingface.co/datasets/spanish-ir/messirve/resolve/"
            "64f6e654ad77f067a96e93e14274cbf4172869b8")
FUENTES = {
    "scifact.tar.gz": (
        "https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz",
        3_115_079, "11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be"),
    "squad-train.json": (
        f"{GITHUB}/rajpurkar/SQuAD-explorer/master/dataset/train-v1.1.json",
        30_288_272, "3527663986b8295af4f7fcdff1ba1ff3f72d07d61a20f487cb238a6ef92fd955"),
    "squad-dev.json": (
        f"{GITHUB}/rajpurkar/SQuAD-explorer/master/dataset/dev-v1.1.json",
        4_854_279, "95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9"),
    "xquad-es.json": (
        f"{GITHUB}/google-deepmind/xquad/master/xquad.es.json",
        684_322, "dcbae93ec3a9f4b9e78fd834a171d6f96c1a875e10e15b7530b7e4ef4971e37e"),
    "xquad-en.json": (
        f"{GITHUB}/google-deepmind/xquad/master/xquad.en.json",
        609_383, "e4c57d1c9143aaa1c5d265ba5987a65f4e69528d2a98f29d6e75019b10344f29"),
    "messirve-mx.parquet": (
        f"{MESSIRVE}/mx/test-00000-of-00001.parquet",
        2_398_579, "3b83f80ddecda36369d44dcafb2fae0920702d8ff28d5ad0e780c19882f7f784"),
    "messirve-test.parquet": (
        f"{MESSIRVE}/full/test-00000-of-00001.parquet",
        45_372_556, "d43001d843fef10857805b011ee0a2e3d95a2654fe0d38709ac6b3408637b19d"),
    "messirve-train.parquet": (
        f"{MESSIRVE}/full/train-00000-of-00001.parquet",
        135_730_979, "593204a798b713c569bd225f30079de25adbde0fede54f15b86fcbf0d2fb99d7"),
}
MODELOS = ("tfidf", "bm25")
K = 100

Coleccion = namedtuple("Coleccion", "documentos consultas relevantes")


@dataclass(frozen=True)
class Resultado:
    documentos: tuple[tuple[int, float], ...]
    tiempo_ns: int
    recorridas: int
    coincidentes: int
    construccion_ns: int
    bytes_indice: int
    total: int
    terminos: int
    entradas: int


def buscar(motor, ruta, modelo, k, consultas):
    """Una respuesta por consulta, con pares de línea del documento y puntaje.

    Con modelo None cada consulta es la línea de un documento y se buscan los más parecidos."""
    if any("\n" in q or "\r" in q for q in consultas):
        raise ValueError("Cada consulta debe ocupar una línea")
    proceso = subprocess.run(
        [str(motor.resolve()), *(["documentos", modelo] if modelo else ["parecidos"]), str(k), str(ruta)],
        input="".join(q + "\n" for q in consultas).encode(), capture_output=True, check=True)
    filas = csv.reader(io.StringIO(proceso.stdout.decode()), strict=True)
    if next(filas, None) != CABECERA:
        raise ValueError("Cabecera inesperada")
    listas = [[] for _ in consultas]
    medidas = [None] * len(consultas)
    for q, rango, documento, puntaje, *resto in filas:
        i = int(q) - 1
        medidas[i] = tuple(map(int, resto))
        if int(rango):
            if int(rango) != len(listas[i]) + 1:
                raise ValueError("Rango inesperado")
            listas[i].append((int(documento), float(puntaje)))
    if None in medidas:
        raise ValueError("Faltan consultas")
    return [Resultado(tuple(d), *m) for d, m in zip(listas, medidas, strict=True)]


def calidad(ordenados, relevantes):
    """nDCG@10, MRR@10 y recall a 10 y 100, con relevancia de sí o no."""
    aciertos = [d in relevantes for d in ordenados]
    ganancia = sum(1 / log2(i + 2) for i, a in enumerate(aciertos[:10]) if a)
    ideal = sum(1 / log2(i + 2) for i in range(min(10, len(relevantes))))
    primero = next((1 / (i + 1) for i, a in enumerate(aciertos[:10]) if a), 0)
    return (ganancia / ideal, primero,
            sum(aciertos[:10]) / len(relevantes), sum(aciertos[:100]) / len(relevantes))


def linea(texto):
    return " ".join(texto.split())


def scifact(ruta):
    """Afirmaciones científicas y los resúmenes que citan. Usa la partición de desarrollo."""
    with tarfile.open(ruta) as archivo:
        def leer(nombre):
            return [json.loads(f) for f in archivo.extractfile(f"data/{nombre}").read().decode().splitlines()]
        corpus, afirmaciones = leer("corpus.jsonl"), leer("claims_dev.jsonl")
    numero = {d["doc_id"]: i for i, d in enumerate(corpus, 1)}
    return Coleccion([linea(" ".join([d["title"], *d["abstract"]])) for d in corpus],
                     [linea(a["claim"]) for a in afirmaciones],
                     [{numero[c] for c in a["cited_doc_ids"]} for a in afirmaciones])


def preguntas(evaluacion, *otros):
    """Párrafos como documentos. Cada pregunta busca el párrafo del que salió."""
    numero, consultas, relevantes = {}, [], []
    for ruta in (evaluacion, *otros):
        for articulo in json.loads(ruta.read_text(encoding="utf-8"))["data"]:
            for parrafo in articulo["paragraphs"]:
                i = numero.setdefault(linea(parrafo["context"]), len(numero) + 1)
                if ruta == evaluacion:
                    consultas += [linea(q["question"]) for q in parrafo["qas"]]
                    relevantes += [{i}] * len(parrafo["qas"])
    return Coleccion(list(numero), consultas, relevantes)


def parrafos(filas_mexico, *otras):
    """Une filas (consulta, párrafo). Las primeras son las consultas que se evalúan."""
    numero = {}
    for _, texto in (f for filas in (filas_mexico, *otras) for f in filas):
        numero.setdefault(linea(texto), len(numero) + 1)
    relevantes = {}
    for consulta, texto in filas_mexico:
        relevantes.setdefault(linea(consulta), set()).add(numero[linea(texto)])
    return Coleccion(list(numero), list(relevantes), list(relevantes.values()))


def messirve(*rutas):
    """Búsquedas hechas desde México y los párrafos de Wikipedia de todos los países."""
    try:
        from pyarrow.parquet import read_table
    except ImportError as error:
        raise ValueError("MessIRve requiere pyarrow. Instálalo o usa --sin-messirve") from error
    tablas = (read_table(r, columns=["query", "docid_text"]).to_pydict() for r in rutas)
    return parrafos(*(list(zip(t["query"], t["docid_text"], strict=True)) for t in tablas))


def obtener(directorio, nombre, descargar):
    direccion, tamano, sha = FUENTES[nombre]
    destino = directorio / nombre
    if not destino.exists() and descargar:
        # Publicar la copia solo después de verificar la descarga íntegra.
        with NamedTemporaryFile(dir=directorio) as temporal:
            with urlopen(direccion, timeout=90) as respuesta:
                temporal.write(respuesta.read(tamano + 1))
            temporal.flush()
            verificar(Path(temporal.name), tamano, sha)
            destino.hardlink_to(temporal.name)
    verificar(destino, tamano, sha)
    return destino


def colecciones(directorio, descargar, con_messirve=True):
    rutas = {nombre: obtener(directorio, nombre, descargar) for nombre in FUENTES
             if con_messirve or not nombre.startswith("messirve")}
    elegidas = {
        "SciFact, inglés": scifact(rutas["scifact.tar.gz"]),
        "SQuAD, inglés": preguntas(rutas["squad-dev.json"], rutas["squad-train.json"]),
        "XQuAD, español": preguntas(rutas["xquad-es.json"]),
        "XQuAD, inglés": preguntas(rutas["xquad-en.json"]),
    }
    if con_messirve:
        elegidas["MessIRve, español"] = messirve(*(rutas[f"messirve-{p}.parquet"] for p in ("mx", "test", "train")))
    return elegidas


def evaluar(motor, directorio, nombre, coleccion):
    """Filas del informe, una por modelo, y los datos del índice."""
    with NamedTemporaryFile(dir=directorio, suffix=".txt") as archivo:
        archivo.write(("\n".join(coleccion.documentos) + "\n").encode())
        archivo.flush()
        filas = []
        for modelo in MODELOS:
            r = buscar(motor, Path(archivo.name), modelo, K, coleccion.consultas)
            notas = [calidad([d for d, _ in x.documentos], rel)
                     for x, rel in zip(r, coleccion.relevantes, strict=True)]
            tiempos = sorted(x.tiempo_ns for x in r)
            filas.append((nombre, modelo, *(fmean(n) for n in zip(*notas, strict=True)),
                          median(tiempos) / 1e6, tiempos[(95 * len(tiempos) + 99) // 100 - 1] / 1e6,
                          100 * fmean(x.coincidentes for x in r) / len(coleccion.documentos)))
        return filas, r[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("datos", type=Path, help="Directorio de las colecciones, fuera del repositorio")
    parser.add_argument("salida", type=Path, help="Archivo Markdown con los agregados")
    parser.add_argument("--descargar", action="store_true")
    parser.add_argument("--sin-messirve", action="store_true", help="Omite la colección que requiere pyarrow")
    args = parser.parse_args()
    tablas = [["# TF-IDF y BM25 · resultados", "", "## Índices", "",
               "| Colección | Documentos | Consultas | Términos | Entradas | Construcción ms | MiB |",
               "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"],
              ["", "## Calidad y tiempo", "",
               "| Colección | Modelo | nDCG@10 | MRR@10 | Recall@10 | Recall@100 | p50 ms | p95 ms | Documentos con algún término |",
               "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]]
    try:
        datos = externo(args.datos)
        datos.mkdir(parents=True, exist_ok=True)
        for nombre, coleccion in colecciones(datos, args.descargar, not args.sin_messirve).items():
            filas, r = evaluar(args.motor, datos, nombre, coleccion)
            tablas[0].append(f"| {nombre} | {r.total} | {len(coleccion.consultas)} | {r.terminos} | {r.entradas} "
                             f"| {r.construccion_ns / 1e6:.1f} | {r.bytes_indice / 2**20:.1f} |")
            for coleccion_, modelo, *notas, p50, p95, tocados in filas:
                tablas[1].append(f"| {coleccion_} | {modelo} | " + " | ".join(f"{x:.3f}" for x in notas)
                                 + f" | {p50:.3f} | {p95:.3f} | {tocados:.1f} % |")
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text("\n".join(tablas[0] + tablas[1]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
