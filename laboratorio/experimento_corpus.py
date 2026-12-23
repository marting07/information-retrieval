"""Contrasta el barrido con el BKT en dos vocabularios reales, sin exportar palabras."""

import argparse
import math
import random
import sys
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from laboratorio.buscar import buscar
from laboratorio.corpus import NORMALIZADOS, externo, verificar
from laboratorio.experimento_bkt import latencia

N = 1_000_000
PARES = 12
REPETICIONES = 3
IDIOMAS = {"es": "Español", "en": "Inglés"}
MODOS = (("radio", 1, "Radio 1"), ("knn", 5, "5 vecinos"))


def consultas(palabras, pares=PARES):
    """Intercala palabras presentes y omisiones ausentes de fuentes diferentes."""
    universo = set(palabras)
    rng = random.Random(1730)
    indices = list(range(min(100_000, len(palabras))))
    rng.shuffle(indices)
    lote = []
    for i in indices:
        original = palabras[i]
        if not 6 <= len(original) <= 12:
            continue
        if len(lote) % 2 == 0:
            lote.append(original)
        else:
            j = rng.randrange(1, len(original)-1)
            error = original[:j] + original[j+1:]
            if error not in universo and error not in lote:
                lote.append(error)
        if len(lote) == 2 * pares:
            return lote
    raise ValueError("Vocabulario insuficiente para consultas sin solapamiento")


def preparar_muestra(directorio, idioma, ruta):
    origen = directorio / f"{idioma}.txt"
    verificar(origen, *NORMALIZADOS[idioma])
    palabras = origen.read_text(encoding="utf-8").splitlines()[:N]
    if len(palabras) != N:
        raise ValueError("Muestra incompleta")
    lote = consultas(palabras)
    random.Random(1729).shuffle(palabras)
    ruta.write_text("\n".join(palabras) + "\n", encoding="utf-8", newline="\n")
    return lote


def comparar(motor, ruta, lote, modo, valor, primero_bkt, n=N):
    entrada = lote * (1 + REPETICIONES)
    datos = {}
    for bkt in (primero_bkt, not primero_bkt):
        datos[bkt] = buscar(motor, ruta, modo, valor, entrada, bkt=bkt)
    for i, (ref, r) in enumerate(zip(datos[False], datos[True], strict=True)):
        if ref.vecinos != r.vecinos or ref.evaluaciones != n or r.bkt.nodos != n:
            raise ValueError("El BKT difiere del barrido o del tamaño previsto")
        if not ref.vecinos or ref.vecinos[0].distancia != i % 2:
            raise ValueError("Distancia inesperada para la consulta de control")
    return datos[False][len(lote):], datos[True][len(lote):]


def mediciones(motor, directorio):
    with TemporaryDirectory(dir=directorio) as temporal:
        ruta = Path(temporal) / "muestra.txt"
        for i, idioma in enumerate(IDIOMAS):
            lote = preparar_muestra(directorio, idioma, ruta)
            for j, (modo, valor, nombre) in enumerate(MODOS):
                print(IDIOMAS[idioma], nombre, flush=True)
                ref, arbol = comparar(motor, ruta, lote, modo, valor, (i+j) % 2 == 1)
                yield IDIOMAS[idioma], nombre, ref, arbol


def informe(motor, directorio):
    filas, detalle, indices = [], [], []
    for idioma, nombre, ref, arbol in mediciones(motor, externo(directorio)):
        b = arbol[0].bkt
        t0, p0 = latencia(ref)
        t1, p1 = latencia(arbol)
        dist = mean(r.evaluaciones for r in arbol)
        ahorro = mean(a.tiempo_ns - r.tiempo_ns for a, r in zip(ref, arbol, strict=True))
        umbral = str(math.ceil(b.construccion_ns / ahorro)) if ahorro > 0 else "—"
        filas.append(f"| {idioma} | {nombre} | {t0:.3f} | {p0:.3f} | {t1:.3f} | {p1:.3f} | "
                     f"{t0/t1:.2f}× | {dist:.1f} | {100*(1-dist/N):.2f} % |")
        indices.append(f"| {idioma} | {nombre} | {b.distancias_construccion} | "
                       f"{b.construccion_ns/1e6:.2f} | {b.bytes_indice/2**20:.2f} | "
                       f"{ahorro/1e6:.3f} | {umbral} |")
        for k, tipo in enumerate(("Presente", "Omisión")):
            a, r = ref[k::2], arbol[k::2]
            t0, p0 = latencia(a)
            t1, p1 = latencia(r)
            detalle.append(f"| {idioma} | {nombre} | {tipo} | {t0:.3f} | {p0:.3f} | "
                           f"{t1:.3f} | {p1:.3f} | {mean(x.evaluaciones for x in r):.1f} | "
                           f"{mean(x.bkt.ramas_podadas for x in r):.1f} |")
    total = 2 * PARES * REPETICIONES
    lineas = [
        "# Primera comparación sobre vocabularios de subtítulos", "",
        f"Un millón de formas distintas por idioma. El árbol BK devolvió la misma lista ordenada "
        f"que el barrido en las {total*len(filas)} consultas medidas y en el calentamiento.", "",
        f"Cada fila resume {total} observaciones tras el calentamiento. Los tiempos están en ms. "
        "La razón divide las medianas del barrido y el BKT. Distancias es la media del BKT. "
        "El ahorro de distancias se calcula frente a un millón por consulta.", "",
        "| Idioma | Consulta | Barrido p50 | p95 | BKT p50 | p95 | Razón | Distancias | Ahorro |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |", *filas,
        "", "## Construcción y amortización", "",
        "Una construcción por fila. Los MiB solo incluyen los vectores persistentes del árbol. "
        "El umbral estima cuántas consultas del mismo tipo recuperan la construcción a partir "
        "del ahorro medio por consulta. El guion indica que el ahorro medio fue nulo o negativo.", "",
        "| Idioma | Consulta | Distancias al construir | ms | MiB | Ahorro medio en ms | Umbral |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |", *indices,
    ]
    if sys.platform in ("linux", "darwin"):
        import resource
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        mib = rss / (1024**2 if sys.platform == "darwin" else 1024)
        lineas.extend(["", f"Máxima memoria residente entre procesos del motor · {mib:.2f} MiB."])
    lineas.extend([
        "", "## Desglose por tipo de entrada", "",
        f"Cada fila contiene {total//2} observaciones. Distancias y ramas descartadas son medias del BKT.", "",
        "| Idioma | Consulta | Entrada | Barrido p50 | p95 | BKT p50 | p95 | Distancias | Ramas |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |", *detalle,
        "", "[Fuentes, preparación y límites](README.md) · [Generador](../../laboratorio/experimento_corpus.py)",
    ])
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("directorio", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    texto = informe(args.motor, args.directorio)
    args.destino.mkdir(parents=True, exist_ok=True)
    (args.destino / "informe.md").write_text(texto, encoding="utf-8")
