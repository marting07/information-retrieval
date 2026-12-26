"""Mide el grafo NSW: enlaces, visitas por inserción y orden de los documentos."""

import argparse
import subprocess
from pathlib import Path
from statistics import fmean, median
from tempfile import NamedTemporaryFile

from laboratorio.corpus import externo
from laboratorio.documentos import buscar, obtener
from laboratorio.grafos import K, ejecutar, separar
from laboratorio.parecidos import de_messirve, de_preguntas
from laboratorio.vectores import recall

PRESUPUESTOS = (1000, 2000, 4000)
# Enlaces por inserción, visitas por inserción y orden. Solo cambia uno a la vez.
FORMAS = (("6", "1000", "orden"), ("12", "500,1000,2000", "orden"), ("24", "1000", "orden"), ("12", "1000", "azar"))


def evaluar(motor, directorio, nombre, textos, cuantas, semilla):
    indexados, consultas = separar(textos, cuantas, semilla)
    filas = []
    with NamedTemporaryFile(dir=directorio, suffix=".txt") as archivo:
        archivo.write(("\n".join(indexados) + "\n").encode())
        archivo.flush()
        ruta = Path(archivo.name)
        exactos = buscar(motor, ruta, "tfidf", K, consultas)
        for enlaces, visitas, orden in FORMAS:
            medidas = ejecutar(motor, ["nsw", enlaces, visitas, orden], ruta, K, PRESUPUESTOS, consultas)
            for grafo in dict.fromkeys(g for g, _ in medidas):
                _, enlaces_, visitas_ = grafo.split("-")
                celdas = []
                for p in PRESUPUESTOS:
                    r = medidas[grafo, p]
                    calidad = fmean(recall(e.documentos, v.documentos) for e, v in zip(exactos, r, strict=True))
                    celdas.append(f"{100 * calidad:.1f} % · {median(v.tiempo_ns for v in r) / 1e6:.2f}")
                m = medidas[grafo, PRESUPUESTOS[0]][0]
                filas.append(f"| {nombre} | {enlaces_} | {visitas_} | {orden} | {m.enlaces / m.total:.1f} "
                             f"| {m.grafo_ns / 1e9:.1f} | {m.bytes_indice / 2**20:.0f} | " + " | ".join(celdas) + " |")
    exacto = median(e.tiempo_ns for e in exactos) / 1e6
    return filas, f"| {nombre} | {len(indexados)} | {len(consultas)} | {exacto:.3f} |"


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
        "# Grafo NSW · resultados", "",
        "| Colección | Documentos indexados | Consultas apartadas | Búsqueda exacta p50 ms |",
        "| --- | ---: | ---: | ---: |", *(r for _, r in informes), "",
        f"Las tres últimas columnas dan recall@{K} y p50 en ms, según los documentos visitados por consulta.", "",
        "| Colección | Enlaces al insertar | Visitas al insertar | Orden | Enlaces por documento | Construcción s | MiB | "
        + " | ".join(map(str, PRESUPUESTOS)) + " |",
        "| --- | ---: | ---: | --- |" + " ---: |" * (3 + len(PRESUPUESTOS)),
        *(f for filas, _ in informes for f in filas)]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
