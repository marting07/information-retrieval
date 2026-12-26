"""Mide la búsqueda de documentos parecidos. Acierta si encuentra párrafos del mismo artículo."""

import argparse
import json
import subprocess
from collections import Counter
from pathlib import Path
from random import Random
from statistics import fmean, median
from tempfile import NamedTemporaryFile

from laboratorio.corpus import externo
from laboratorio.documentos import buscar, linea, obtener

K = 10


def de_preguntas(*rutas):
    """Pares (párrafo, artículo) de SQuAD o XQuAD. Conserva la primera aparición de cada texto."""
    pares = {}
    for ruta in rutas:
        for i, articulo in enumerate(json.loads(ruta.read_text(encoding="utf-8"))["data"]):
            for parrafo in articulo["paragraphs"]:
                pares.setdefault(linea(parrafo["context"]), (ruta.name, i))
    return pares


def de_messirve(*rutas):
    """Pares (párrafo, artículo) de MessIRve. El artículo es la parte de docid antes de «#»."""
    from pyarrow.parquet import read_table
    pares = {}
    for ruta in rutas:
        tabla = read_table(ruta, columns=["docid", "docid_text"]).to_pydict()
        for docid, texto in zip(tabla["docid"], tabla["docid_text"], strict=True):
            pares.setdefault(linea(texto), docid.partition("#")[0])
    return pares


def elegir(articulos, cuantas, semilla):
    """Líneas de documentos cuyo artículo tiene al menos otro párrafo."""
    partes = Counter(articulos)
    posibles = [i for i, a in enumerate(articulos, 1) if partes[a] > 1]
    return sorted(Random(semilla).sample(posibles, min(cuantas, len(posibles))))


def aciertos(articulos, linea_, encontrados):
    """Si el primero es del mismo artículo y qué parte de los posibles aparece entre los K primeros."""
    propio = articulos[linea_ - 1]
    iguales = [articulos[d - 1] == propio for d in encontrados[:K]]
    return bool(iguales and iguales[0]), sum(iguales) / min(K, articulos.count(propio) - 1)


def evaluar(motor, directorio, nombre, pares, cuantas, semilla):
    articulos = list(pares.values())
    lineas = elegir(articulos, cuantas, semilla)
    with NamedTemporaryFile(dir=directorio, suffix=".txt") as archivo:
        archivo.write(("\n".join(pares) + "\n").encode())
        archivo.flush()
        r = buscar(motor, Path(archivo.name), None, K, list(map(str, lineas)))
    notas = [aciertos(articulos, i, [d for d, _ in x.documentos]) for i, x in zip(lineas, r, strict=True)]
    primero, parte = (100 * fmean(n) for n in zip(*notas, strict=True))
    tiempos = sorted(x.tiempo_ns for x in r)
    return (f"| {nombre} | {len(pares)} | {len(set(articulos))} | {len(lineas)} | {primero:.1f} % | {parte:.1f} % "
            f"| {median(tiempos) / 1e6:.3f} | {tiempos[(95 * len(tiempos) + 99) // 100 - 1] / 1e6:.3f} "
            f"| {median(x.recorridas for x in r):.0f} | {100 * fmean(x.coincidentes for x in r) / len(pares):.1f} % "
            f"| {r[0].construccion_ns / 1e6:.0f} | {r[0].bytes_indice / 2**20:.1f} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("datos", type=Path, help="Directorio de las colecciones, fuera del repositorio")
    parser.add_argument("salida", type=Path, help="Archivo Markdown con los agregados")
    parser.add_argument("--descargar", action="store_true")
    parser.add_argument("--consultas", type=int, default=1000)
    parser.add_argument("--semilla", type=int, default=1729)
    args = parser.parse_args()
    try:
        datos = externo(args.datos)
        datos.mkdir(parents=True, exist_ok=True)

        def rutas(*nombres):
            return [obtener(datos, n, args.descargar) for n in nombres]
        colecciones = {
            "XQuAD, español": de_preguntas(*rutas("xquad-es.json")),
            "XQuAD, inglés": de_preguntas(*rutas("xquad-en.json")),
            "SQuAD, inglés": de_preguntas(*rutas("squad-dev.json", "squad-train.json")),
            "MessIRve, español": de_messirve(*rutas(*(f"messirve-{p}.parquet" for p in ("mx", "test", "train")))),
        }
        filas = [evaluar(args.motor, datos, nombre, pares, args.consultas, args.semilla)
                 for nombre, pares in colecciones.items()]
    except (ValueError, OSError, ImportError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text("\n".join([
        "# Documentos parecidos · resultados", "",
        "| Colección | Documentos | Artículos | Consultas | El primero es del mismo artículo | Mismo artículo entre los 10 "
        "| p50 ms | p95 ms | Entradas recorridas (mediana) | Documentos con algún término | Construcción ms | MiB |",
        "| --- |" + " ---: |" * 11, *filas]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
