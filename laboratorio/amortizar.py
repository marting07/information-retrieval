"""Calcula a partir de cuántas consultas conviene construir cada índice."""

import argparse
import random
import subprocess
from pathlib import Path
from statistics import fmean
from tempfile import TemporaryDirectory

from laboratorio.buscar import buscar
from laboratorio.corpus import externo
from laboratorio.escala import Plan, preparar
from laboratorio.experimento_permutantes import recall
from laboratorio.fqt_escala import comparar

EXACTOS = {"Filtrado": {"filtrado": True}, "BKT": {"bkt": True}, "FQA 24": {"fqa": 24}, "FQT 64": {"fqt": 64}}
MODOS = (("radio", 1), ("radio", 2), ("radio", 3), ("knn", 10))
INVERTIDO = (1024, 16)  # referencias y cuántas cercanas guarda cada palabra
COMPLETO = 64  # referencias del índice que guarda permutaciones enteras
CANDIDATOS = 20  # los permutantes verifican una de cada tantas palabras


def tramos(costos):
    """Método con menor costo total según el número de consultas.

    `costos` da la construcción y la media por consulta de cada método, en la misma
    unidad. Devuelve pares (primera consulta, método) que cubren desde una consulta.
    """
    def total(nombre, consultas):
        construir, media = costos[nombre]
        return construir + consultas * media

    desde = 1
    actual = min(costos, key=lambda m: (total(m, 1), costos[m][1]))
    salida = [(desde, actual)]
    while True:
        construir, media = costos[actual]
        # Solo puede adelantarlo un método que gane tiempo en cada consulta.
        cruces = [(max(desde, int((c - construir) // (media - t)) + 1), t, m)
                  for m, (c, t) in costos.items() if t < media]
        if not cruces:
            return salida
        desde, _, actual = min(cruces)
        salida.append((desde, actual))


def equilibrio(indice, barrido):
    """Primera cantidad de consultas en que el índice cuesta menos que el barrido, o None."""
    return next((desde for desde, m in tramos({"indice": indice, "barrido": barrido}) if m == "indice"), None)


def costo(filas):
    """Construcción y media por consulta en ms, y MiB del índice."""
    indices = [i for r in filas if (i := r.bkt or r.fqa or r.fqt or r.invertido or r.permutantes)]
    media = fmean(r.tiempo_ns for r in filas) / 1e6
    if not indices:
        return 0.0, media, 0.0
    return (fmean(i.construccion_ns for i in indices) / 1e6, media,
            fmean(i.bytes_indice for i in indices) / 2**20)


def describir(cortes):
    partes = []
    for i, (desde, nombre) in enumerate(cortes):
        if i + 1 < len(cortes):
            partes.append(f"{nombre} hasta {cortes[i + 1][0] - 1}")
        else:
            partes.append(f"{nombre} desde {desde}" if i else f"{nombre} siempre")
    return ", ".join(partes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("salida", type=Path, help="Archivo Markdown con los agregados")
    parser.add_argument("--formas", type=int, nargs="+", default=(10_000, 100_000, 1_000_000))
    parser.add_argument("--consultas", type=int, default=100)
    parser.add_argument("--semillas", type=int, nargs="+", default=(1729, 1730, 1731))
    parser.add_argument("--idiomas", nargs="+", choices=("es", "en"), default=("es", "en"))
    args = parser.parse_args()
    if min(args.formas) < 1 or args.consultas < 1:
        parser.error("Se necesita al menos una forma y una consulta")
    resumen, detalle = [], []
    try:
        datos = externo(args.corpus)
        with TemporaryDirectory(dir=datos) as carpeta:
            ruta = Path(carpeta) / "muestra.txt"
            corpus = preparar(datos, Plan(idiomas=tuple(args.idiomas)))
            for idioma, (palabras, calentamiento, lote) in corpus.items():
                consultas = lote[:args.consultas]
                for formas in args.formas:
                    medidas, calidad = {}, {}
                    for turno, semilla in enumerate(args.semillas):
                        muestra = palabras[:formas]
                        random.Random(semilla).shuffle(muestra)
                        ruta.write_text("\n".join(muestra) + "\n", encoding="utf-8", newline="\n")
                        for modo, valor in MODOS:
                            salidas = comparar(args.motor, ruta, modo, valor, calentamiento, consultas, EXACTOS, turno)
                            if not turno:  # construirlo es caro y basta una semilla
                                b = max(1, formas // CANDIDATOS)
                                for nombre, opciones in (("Completo", {"permutantes": (COMPLETO, b)}),
                                                         ("Invertido", {"invertido": (*INVERTIDO, b)})):
                                    filas = buscar(args.motor, ruta, modo, valor, calentamiento + consultas, **opciones)
                                    salidas[nombre] = filas[len(calentamiento):]
                                    valores = [recall(x.vecinos, y.vecinos) for x, y in
                                               zip(salidas["Filtrado"], salidas[nombre], strict=True)]
                                    calidad[modo, valor, nombre] = fmean(v for v in valores if v is not None)
                            for nombre, filas in salidas.items():
                                medidas.setdefault((modo, valor), {}).setdefault(nombre, []).extend(filas)
                    for (modo, valor), metodos in medidas.items():
                        consulta = f"radio {valor}" if modo == "radio" else f"{valor} vecinos"
                        clave = f"| {formas} | {idioma} | {consulta}"
                        costos = {m: costo(filas) for m, filas in metodos.items()}
                        cortes = tramos({m: costos[m][:2] for m in EXACTOS})
                        resumen.append(f"{clave} | {describir(cortes)} |")
                        print(resumen[-1], flush=True)
                        for nombre, (construir, media, mib) in costos.items():
                            pago = equilibrio((construir, media), costos["Filtrado"][:2])
                            r = calidad.get((modo, valor, nombre), 1)
                            detalle.append(f"{clave} | {nombre} | {100 * r:.1f} | {construir:.1f} | {media:.3f} | "
                                           f"{mib:.1f} | {'–' if nombre == 'Filtrado' or pago is None else pago} |")
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    lineas = ["# Cuándo se paga cada índice", "",
              f"{len(consultas)} consultas por idioma y semilla. Semillas {', '.join(map(str, args.semillas))}. "
              "Los permutantes usan solo la primera.", "",
              "## Método exacto más barato según el número de consultas", "",
              "| N | Idioma | Consulta | Menor costo total |", "| ---: | --- | --- | --- |", *resumen, "",
              "## Costos", "",
              "«Se paga en» es la primera cantidad de consultas en que construir y buscar cuesta menos que el "
              "barrido filtrado.", "",
              "| N | Idioma | Consulta | Método | Recall % | Construir ms | Media ms | MiB | Se paga en |",
              "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |", *detalle]
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
