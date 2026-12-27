"""Compara grafos k-NN y HSP con la búsqueda exacta de documentos parecidos."""

import argparse
import csv
import io
import subprocess
from collections import defaultdict, namedtuple
from pathlib import Path
from random import Random
from statistics import fmean, median
from tempfile import NamedTemporaryFile

from laboratorio.corpus import externo
from laboratorio.documentos import buscar, obtener
from laboratorio.parecidos import de_messirve, de_preguntas
from laboratorio.vectores import recall

CABECERA = ("graph,budget,query_id,rank,doc_id,score,elapsed_ns,evaluations,"
            "graph_ns,links,index_bytes,neighbors_ns,documents").split(",")
CANDIDATOS = 64
GRADOS = (4, 8, 16, 32)
PRESUPUESTOS = (500, 1000, 2000, 4000, 8000)
K = 10
Visita = namedtuple("Visita", "documentos tiempo_ns evaluaciones grafo_ns enlaces bytes_indice vecinos_ns total")


def recorrer(motor, ruta, candidatos, grados, k, presupuestos, consultas):
    """Por cada (grafo, presupuesto), una respuesta por consulta en HSP y k-NN."""
    return ejecutar(motor, ["grafos", str(candidatos), ",".join(map(str, grados))], ruta, k, presupuestos, consultas)


def ejecutar(motor, orden, ruta, k, presupuestos, consultas):
    if any("\n" in q or "\r" in q for q in consultas):
        raise ValueError("Cada consulta debe ocupar una línea")
    proceso = subprocess.run(
        [str(motor.resolve()), *orden, str(k), ",".join(map(str, presupuestos)), str(ruta)],
        input="".join(q + "\n" for q in consultas).encode(), capture_output=True, check=True)
    filas = csv.reader(io.StringIO(proceso.stdout.decode()), strict=True)
    if next(filas, None) != CABECERA:
        raise ValueError("Cabecera inesperada")
    listas, medidas = defaultdict(list), {}
    for grafo, presupuesto, q, rango, documento, puntaje, *resto in filas:
        clave = grafo, int(presupuesto), int(q)
        medidas[clave] = tuple(map(int, resto))
        if int(rango):
            listas[clave].append((int(documento), float(puntaje)))
    # Los grafos salen en el orden en que se construyeron.
    return {(g, p): [Visita(tuple(listas[g, p, q]), *medidas[g, p, q]) for q in range(1, len(consultas) + 1)]
            for g, p in dict.fromkeys(clave[:2] for clave in medidas)}


def separar(textos, cuantas, semilla):
    """Aparta consultas que no están en la colección indexada."""
    fuera = set(Random(semilla).sample(range(len(textos)), cuantas))
    return [t for i, t in enumerate(textos) if i not in fuera], [textos[i] for i in sorted(fuera)]


def evaluar(motor, directorio, nombre, textos, cuantas, semilla):
    indexados, consultas = separar(textos, cuantas, semilla)
    with NamedTemporaryFile(dir=directorio, suffix=".txt") as archivo:
        archivo.write(("\n".join(indexados) + "\n").encode())
        archivo.flush()
        ruta = Path(archivo.name)
        exactos = buscar(motor, ruta, "tfidf", K, consultas)
        visitas = recorrer(motor, ruta, CANDIDATOS, GRADOS, K, PRESUPUESTOS, consultas)
    busquedas, grafos = [], {}
    for (grafo, presupuesto), r in visitas.items():
        calidad = fmean(recall(e.documentos, v.documentos) for e, v in zip(exactos, r, strict=True))
        busquedas.append(f"| {nombre} | {grafo} | {presupuesto} | {100 * calidad:.1f} % "
                         f"| {median(v.tiempo_ns for v in r) / 1e6:.3f} |")
        grafos[grafo] = (f"| {nombre} | {grafo} | {r[0].enlaces / r[0].total:.1f} | {r[0].vecinos_ns / 1e9:.1f} "
                         f"| {r[0].grafo_ns / 1e9:.2f} | {r[0].bytes_indice / 2**20:.0f} |")
    exacto = median(e.tiempo_ns for e in exactos) / 1e6
    busquedas.insert(0, f"| {nombre} | exacto | | 100 % | {exacto:.3f} |")
    return busquedas, list(grafos.values()), f"| {nombre} | {len(indexados)} | {len(consultas)} |"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("datos", type=Path, help="Directorio de las colecciones, fuera del repositorio")
    parser.add_argument("salida", type=Path, help="Archivo Markdown con los agregados")
    parser.add_argument("--descargar", action="store_true")
    parser.add_argument("--consultas", type=int, default=300)
    parser.add_argument("--semilla", type=int, default=1729)
    args = parser.parse_args()
    try:
        datos = externo(args.datos)
        datos.mkdir(parents=True, exist_ok=True)

        def rutas(*nombres):
            return [obtener(datos, n, args.descargar) for n in nombres]
        partes = [
            ("SQuAD, inglés", de_preguntas(*rutas("squad-dev.json", "squad-train.json"))),
            ("MessIRve, español", de_messirve(*rutas(*(f"messirve-{p}.parquet" for p in ("mx", "test", "train"))))),
        ]
        informes = [evaluar(args.motor, datos, nombre, list(pares), args.consultas, args.semilla)
                    for nombre, pares in partes]
    except (ValueError, OSError, ImportError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text("\n".join([
        "# Grafos de vecinos · resultados", "",
        "| Colección | Documentos indexados | Consultas apartadas |", "| --- | ---: | ---: |", *(i[2] for i in informes),
        "", "## Construcción", "", f"Todos parten de los {CANDIDATOS} vecinos exactos de cada documento.", "",
        "| Colección | Grafo | Enlaces por documento | Buscar vecinos s | Elegir enlaces s | MiB |",
        "| --- | --- |" + " ---: |" * 4, *(f for i in informes for f in i[1]),
        "", "## Búsqueda", "", f"| Colección | Grafo | Documentos visitados | Recall@{K} | p50 ms |",
        "| --- | --- | ---: | ---: | ---: |", *(f for i in informes for f in i[0])]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
