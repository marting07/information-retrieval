"""Mide la calidad y el tiempo de los permutantes con vocabularios reales."""

import argparse
import random
import subprocess
from pathlib import Path
from statistics import fmean, median
from tempfile import TemporaryDirectory

from laboratorio.buscar import buscar
from laboratorio.corpus import externo
from laboratorio.escala import Plan, preparar
from laboratorio.experimento_permutantes import recall

REFERENCIAS = (16, 64, 128)
INVERTIDO = (1024, 16)  # referencias y cuántas cercanas guarda cada palabra
MILESIMAS = (1, 10, 50)  # candidatos por cada mil palabras
MODOS = (("radio", 1), ("radio", 2), ("radio", 3), ("knn", 10))
EXACTOS = (("Filtrado", {"filtrado": True}), ("BKT", {"bkt": True}), ("FQA 24", {"fqa": 24}))


def igual_de_cerca(referencia, resultado):
    """Vecinos no más lejanos que el peor de la respuesta exacta, como proporción de ella.

    En k vecinos varios empatan en la última distancia. El recall por identificador
    cuenta como error devolver uno distinto, aunque esté igual de cerca.
    """
    if not referencia:
        return None
    limite = referencia[-1].distancia
    return sum(v.distancia <= limite for v in resultado) / len(referencia)


def media(valores):
    validos = [v for v in valores if v is not None]
    return fmean(validos) if validos else float("nan")


def comparar(motor, ruta, modo, valor, calentamiento, consultas, aproximados):
    """Filas (método, recall, igual de cerca, mediana en ms). Los exactos deben coincidir."""
    def correr(**opciones):
        filas = buscar(motor, ruta, modo, valor, calentamiento + consultas, **opciones)
        return filas[len(calentamiento):]

    referencia = correr()
    filas = []
    for nombre, opciones in (*EXACTOS, *aproximados):
        respuesta = correr(**opciones)
        if (nombre, opciones) in EXACTOS and any(
            a.vecinos != b.vecinos for a, b in zip(referencia, respuesta, strict=True)
        ):
            raise ValueError(f"{nombre} difiere del barrido")
        pares = [(a.vecinos, b.vecinos) for a, b in zip(referencia, respuesta, strict=True)]
        filas.append((nombre, media(recall(*p) for p in pares), media(igual_de_cerca(*p) for p in pares),
                      median(r.tiempo_ns for r in respuesta) / 1e6))
    return filas


def aproximar(formas, referencias, milesimas, invertido=INVERTIDO):
    """Métodos aproximados. Cada uno recibe los mismos presupuestos de candidatos."""
    lotes = [max(1, formas * m // 1000) for m in milesimas]
    return [
        *((f"Completo, {p} referencias, {b} candidatos", {"permutantes": (p, b)})
          for p in referencias for b in lotes),
        *((f"Invertido, {invertido[0]} referencias, {b} candidatos", {"invertido": (*invertido, b)})
          for b in lotes),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("salida", type=Path, help="Archivo Markdown con los agregados")
    parser.add_argument("--formas", type=int, default=1_000_000)
    parser.add_argument("--consultas", type=int, default=100)
    parser.add_argument("--semilla", type=int, default=1729)
    parser.add_argument("--referencias", type=int, nargs="+", default=REFERENCIAS)
    parser.add_argument("--candidatos", type=int, nargs="+", default=MILESIMAS,
                        help="Candidatos por cada mil palabras")
    parser.add_argument("--idiomas", nargs="+", choices=("es", "en"), default=("es", "en"))
    args = parser.parse_args()
    aproximados = aproximar(args.formas, args.referencias, args.candidatos)
    lineas = [f"# Permutantes con {args.formas} formas", "",
              f"{args.consultas} consultas por idioma, semilla {args.semilla}. "
              "Recall y proporción igual de cerca en porcentaje.", "",
              "| Idioma | Consulta | Método | Recall | Igual de cerca | Mediana ms |",
              "| --- | --- | --- | ---: | ---: | ---: |"]
    try:
        datos = externo(args.corpus)
        with TemporaryDirectory(dir=datos) as carpeta:
            ruta = Path(carpeta) / "muestra.txt"
            for idioma, (palabras, calentamiento, lote) in preparar(datos, Plan(idiomas=tuple(args.idiomas))).items():
                muestra = palabras[:args.formas]
                random.Random(args.semilla).shuffle(muestra)
                ruta.write_text("\n".join(muestra) + "\n", encoding="utf-8", newline="\n")
                for modo, valor in MODOS:
                    consulta = f"radio {valor}" if modo == "radio" else f"{valor} vecinos"
                    for nombre, r, cerca, ms in comparar(args.motor, ruta, modo, valor, calentamiento,
                                                         lote[:args.consultas], aproximados):
                        lineas.append(f"| {idioma} | {consulta} | {nombre} | {100*r:.1f} | {100*cerca:.1f} | {ms:.3f} |")
                        print(lineas[-1], flush=True)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
