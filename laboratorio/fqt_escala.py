"""Compara el FQT con los demás métodos exactos en vocabularios reales."""

import argparse
import random
import subprocess
from pathlib import Path
from statistics import fmean, median, quantiles
from tempfile import TemporaryDirectory

from laboratorio.buscar import buscar
from laboratorio.corpus import externo
from laboratorio.escala import Plan, preparar

CAPACIDADES = (4, 16, 64, 256)
MODOS = (("radio", 1), ("radio", 2), ("radio", 3), ("knn", 5), ("knn", 10))
RIVALES = {"Filtrado": {"filtrado": True}, "BKT": {"bkt": True}, "FQA 16": {"fqa": 16}, "FQA 24": {"fqa": 24}}


def comparar(motor, ruta, modo, valor, calentamiento, consultas, metodos, turno=0):
    """Respuestas por método, sin el calentamiento. Todas deben coincidir con el barrido."""
    entradas = calentamiento + consultas
    referencia = buscar(motor, ruta, modo, valor, entradas)
    # Rotar el orden reparte entre los métodos lo que cambie en el equipo.
    nombres = list(metodos)
    corte = turno % len(nombres)
    salidas = {}
    for nombre in nombres[corte:] + nombres[:corte]:
        filas = buscar(motor, ruta, modo, valor, entradas, **metodos[nombre])
        if any(a.vecinos != b.vecinos for a, b in zip(referencia, filas, strict=True)):
            raise ValueError(f"{nombre} difiere del barrido")
        salidas[nombre] = filas[len(calentamiento):]
    return {nombre: salidas[nombre] for nombre in nombres}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("salida", type=Path, help="Archivo Markdown con los agregados")
    parser.add_argument("--formas", type=int, default=1_000_000)
    parser.add_argument("--consultas", type=int, default=100)
    parser.add_argument("--semillas", type=int, nargs="+", default=(1729, 1730, 1731))
    parser.add_argument("--capacidades", type=int, nargs="+", default=CAPACIDADES)
    parser.add_argument("--idiomas", nargs="+", choices=("es", "en"), default=("es", "en"))
    args = parser.parse_args()
    if args.formas < 1 or args.consultas < 2:
        parser.error("Se necesita al menos una forma y dos consultas")
    metodos = RIVALES | {f"FQT {c}": {"fqt": c} for c in args.capacidades}
    lineas = [f"# FQT con {args.formas} formas", "",
              f"{args.consultas} consultas por idioma y semilla. Semillas {', '.join(map(str, args.semillas))}. "
              "Todas las respuestas coincidieron con las del barrido.", "",
              "| Idioma | Consulta | Método | Mediana ms | p95 ms | Distancias % | Construir s | MiB |",
              "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    try:
        datos = externo(args.corpus)
        with TemporaryDirectory(dir=datos) as carpeta:
            ruta = Path(carpeta) / "muestra.txt"
            corpus = preparar(datos, Plan(idiomas=tuple(args.idiomas)))
            for idioma, (palabras, calentamiento, lote) in corpus.items():
                medidas = {}
                for turno, semilla in enumerate(args.semillas):
                    muestra = palabras[:args.formas]
                    random.Random(semilla).shuffle(muestra)
                    ruta.write_text("\n".join(muestra) + "\n", encoding="utf-8", newline="\n")
                    for modo, valor in MODOS:
                        salidas = comparar(args.motor, ruta, modo, valor, calentamiento,
                                           lote[:args.consultas], metodos, turno)
                        for nombre, filas in salidas.items():
                            medidas.setdefault((modo, valor, nombre), []).extend(filas)
                for (modo, valor, nombre), filas in medidas.items():
                    consulta = f"radio {valor}" if modo == "radio" else f"{valor} vecinos"
                    tiempos = [r.tiempo_ns / 1e6 for r in filas]
                    indices = [i for r in filas if (i := r.bkt or r.fqa or r.fqt)]
                    costo = "– | –"
                    if indices:
                        costo = (f"{median(i.construccion_ns for i in indices) / 1e9:.2f} | "
                                 f"{median(i.bytes_indice for i in indices) / 2**20:.0f}")
                    lineas.append(
                        f"| {idioma} | {consulta} | {nombre} | {median(tiempos):.3f} | "
                        f"{quantiles(tiempos, n=20)[-1]:.3f} | "
                        f"{100 * fmean(r.evaluaciones for r in filas) / len(muestra):.1f} | {costo} |")
                    print(lineas[-1], flush=True)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
