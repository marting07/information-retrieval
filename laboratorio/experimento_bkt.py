"""Compara BKT y recorrido exhaustivo con el corpus sintético de la fase 1."""

import argparse
import math
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

from laboratorio.buscar import MedidasBKT, buscar
from laboratorio.experimento import REPETICIONES, SEMILLA, TAMANOS

MODOS = (("radio", 0), ("radio", 1), ("radio", 2), ("knn", 5))


@dataclass(frozen=True)
class Serie:
    n: int
    consulta: str
    indice: MedidasBKT
    distancias: float
    ramas: float
    barrido: tuple[float, float]
    arbol: tuple[float, float]

    @property
    def poda(self):
        return 100 * (1 - self.distancias / self.indice.nodos)


def latencia(respuestas):
    ms = sorted(r.tiempo_ns / 1e6 for r in respuestas)
    return median(ms), ms[math.ceil(0.95 * len(ms)) - 1]


def comparar(motor, ruta, n, consultas):
    lote = consultas * (REPETICIONES + 1)
    for turno, (modo, valor) in enumerate(MODOS):
        # Alternar el orden de ejecución. Cada proceso carga el mismo archivo.
        pares = {}
        for bkt in ((False, True) if turno % 2 == 0 else (True, False)):
            pares[bkt] = buscar(motor, ruta, modo, valor, lote, bkt=bkt)
        for ref, dato in zip(pares[False], pares[True], strict=True):
            if ref.vecinos != dato.vecinos or ref.evaluaciones != n:
                raise ValueError("El BKT difiere del recorrido exhaustivo")
            if dato.bkt is None or not 0 < dato.evaluaciones <= dato.bkt.nodos <= n:
                raise ValueError("Conteo de distancias inválido")
        ref = pares[False][len(consultas):]
        datos = pares[True][len(consultas):]
        yield Serie(n, f"Radio {valor}" if modo == "radio" else "5-NN", datos[0].bkt,
                    mean(d.evaluaciones for d in datos), mean(d.bkt.ramas_podadas for d in datos),
                    latencia(ref), latencia(datos))


def muestras(ruta):
    rng = random.Random(SEMILLA)
    palabras = ["".join(rng.choices("abcdefghijklmnñopqrstuvwxyz", k=8))
                for _ in range(max(TAMANOS))]
    prefijo = [p[:-1] + "0" for p in palabras[:24]]
    for n in TAMANOS:
        ruta.write_text("\n".join(palabras[:n]) + "\n", encoding="utf-8")
        yield n, prefijo
    # Control para el posible sesgo de consultar los primeros pivotes.
    muestra = random.Random(SEMILLA + 1).sample(palabras[24:], 24)
    yield max(TAMANOS), [p[:-1] + "0" for p in muestra]


def medir(motor, ruta):
    for n, consultas in muestras(ruta):
        yield from comparar(motor, ruta, n, consultas)


def grafica(series):
    """Cada panel comparte escala entre los cuatro modos."""
    escala = 310 / max(max(s.barrido[0], s.arbol[0]) for s in series)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 910 410">',
           '<title>Poda y latencia por modo sobre el diccionario mayor</title>',
           '<rect width="910" height="410" fill="white"/>',
           '<g fill="#142f48" font-family="sans-serif" font-size="15">',
           f'<text x="24" y="36" font-size="22" font-weight="bold">{series[0].n} palabras · 24 consultas derivadas del prefijo</text>',
           '<text x="120" y="80">Nodos descartados (%)</text>',
           '<text x="480" y="80">Mediana por consulta (ms)</text>',
           '<text x="480" y="106" fill="#546b82">Exhaustivo</text>',
           '<text x="585" y="106" fill="#006c65">BKT</text>']
    for i, s in enumerate(series):
        y = 146 + i * 70
        svg.extend([
            f'<text x="24" y="{y+6}" font-weight="bold">{s.consulta}</text>',
            f'<rect x="120" y="{y-9}" width="240" height="18" fill="#eaf0f7"/>',
            f'<rect x="120" y="{y-9}" width="{2.4*s.poda:.3f}" height="18" fill="#394eaa"/>',
            f'<text x="372" y="{y+6}">{s.poda:.2f}%</text>',
        ])
        for pos, tiempo, color in [(y-11, s.barrido[0], "#546b82"), (y+11, s.arbol[0], "#006c65")]:
            ancho = escala * tiempo
            svg.extend([
                f'<rect x="480" y="{pos-7}" width="{ancho:.3f}" height="14" fill="{color}"/>',
                f'<text x="{490+ancho:.1f}" y="{pos+5}">{tiempo:.4f}</text>',
            ])
    return "\n".join(svg + ["</g></svg>\n"])


def tabla(series):
    lineas = ["| N | Consulta | Distancias BKT | Ramas podadas | Poda | Exhaustivo p50 / p95 | BKT p50 / p95 |",
              "| ---: | :--- | ---: | ---: | ---: | ---: | ---: |"]
    for s in series:
        lineas.append(f"| {s.n} | {s.consulta} | {s.distancias:.1f} | {s.ramas:.1f} | {s.poda:.2f}% | "
                      f"{s.barrido[0]:.4f} / {s.barrido[1]:.4f} | {s.arbol[0]:.4f} / {s.arbol[1]:.4f} |")
    return lineas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        filas = list(medir(args.motor, Path(temp) / "muestra.txt"))
    referencia, control = filas[:-len(MODOS)], filas[-len(MODOS):]
    mayor = referencia[-len(MODOS):]
    lineas = [
        "# Árbol BK frente al recorrido exhaustivo", "",
        f"Coincidencia exacta en las {len(filas)*24*REPETICIONES} comparaciones medidas. "
        "Cada fila resume 120 consultas por método, sin calentamiento. Tiempos en milisegundos.",
        "", "![Poda y latencia por consulta](comparacion.svg)", "",
        "## Consultas de la fase 1", "",
        "El recorrido exhaustivo calcula N distancias. Las columnas de distancias y ramas del BKT "
        "son medias por consulta. La poda indica qué porcentaje de nodos se evitó.", "",
        *tabla(referencia), "", "## Control con palabras posteriores a las primeras 24", "",
        *tabla(control), "", "## Construcción", "",
        "Mediana de cuatro construcciones por tamaño en la serie de referencia. "
        "El espacio reservado por los vectores excluye las palabras del diccionario.", "",
        "| N | Nodos | Distancias de construcción | Construcción (ms) | Índice (KiB) |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for n in TAMANOS:
        medidas = [s.indice for s in referencia if s.n == n]
        m = medidas[0]
        tiempo = median(i.construccion_ns for i in medidas) / 1e6
        lineas.append(f"| {n} | {m.nodos} | {m.distancias_construccion} | {tiempo:.4f} | {m.bytes_indice/1024:.1f} |")
    if sys.platform in ("linux", "darwin"):
        import resource
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        mib = rss / (1024 ** 2 if sys.platform == "darwin" else 1024)
        lineas.extend(["", f"Máximo de memoria residente entre los procesos del motor · {mib:.2f} MiB."])
    args.destino.mkdir(exist_ok=True, parents=True)
    (args.destino / "comparacion.svg").write_text(grafica(mayor), encoding="utf-8")
    (args.destino / "informe.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
