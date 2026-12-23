"""Mide recall@5 frente al costo de selección y verificación con permutantes."""

import argparse
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

from laboratorio.buscar import buscar
from laboratorio.experimento import REPETICIONES, SEMILLA, TAMANOS
from laboratorio.experimento_bkt import latencia, muestras

REFERENCIAS = (4, 16, 32)
PORCENTAJES = (1, 5, 10, 25, 50, 100)
K = 5


@dataclass(frozen=True)
class Serie:
    n: int
    p: int
    b: int
    recall: float
    vacias: int
    distancias: float
    p50: float
    p95: float


def recall(referencia, resultado):
    ids = {v.id for v in referencia}
    if not ids:
        return None
    return len(ids.intersection(v.id for v in resultado)) / len(ids)


def evaluar(motor, ruta):
    series = []
    indices = []
    for i, (n, _) in enumerate(muestras(ruta)):
        if i == len(TAMANOS):
            break
        palabras = ruta.read_text(encoding="utf-8").splitlines()
        # Excluir todo el prefijo de referencias para las tres configuraciones.
        muestra = random.Random(SEMILLA + 1).sample(palabras[max(REFERENCIAS):], 24)
        consultas = [p[:-1] + "0" for p in muestra]
        lote = consultas * (REPETICIONES + 1)
        opciones = [(p, max(K, (n*porc + 99)//100)) for p in REFERENCIAS for porc in PORCENTAJES]
        opciones.append((0, n))
        inicio = (i * 5) % len(opciones)
        datos = {}
        for p, b in opciones[inicio:] + opciones[:inicio]:
            datos[p, b] = buscar(motor, ruta, "knn", K, lote, permutantes=(p, b) if p else None)
        referencia = datos[0, n]
        for p, b in opciones:
            filas = datos[p, b]
            for ref, r in zip(referencia, filas, strict=True):
                if b == n and ref.vecinos != r.vecinos:
                    raise ValueError("El presupuesto completo difiere del barrido")
                if len(r.vecinos) != K or (p and r.permutantes.candidatos != b):
                    raise ValueError("Cantidad inesperada de vecinos o candidatos")
            medidas = filas[len(consultas):]
            calidad = [recall(ref.vecinos, r.vecinos)
                       for ref, r in zip(referencia[len(consultas):], medidas, strict=True)]
            validas = [v for v in calidad if v is not None]
            series.append(Serie(n, p, b, mean(validas) if validas else 0, calidad.count(None),
                                mean(r.evaluaciones for r in medidas), *latencia(medidas)))
        for p in REFERENCIAS:
            construcciones = [filas[0].permutantes for (ref, _), filas in datos.items() if p == ref]
            tiempo = median(m.construccion_ns for m in construcciones) / 1e6
            indices.append((n, p, construcciones[0], tiempo))
    return series, indices


def grafica(series):
    n = max(TAMANOS)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 440">',
        '<rect width="880" height="440" fill="#080f21"/>',
        '<g font-family="Arial,sans-serif" font-size="14" fill="#e3e9f5">',
        f'<text x="32" y="38" font-size="21">Recall@{K} frente a cálculos de Levenshtein · {n} palabras</text>',
        '<text x="70" y="73">Recall (%)</text>',
        '<text x="314" y="418">Distancias por consulta (% del barrido)</text>',
    ]
    for j in range(6):
        x, y = 80 + 144*j, 360 - 54*j
        svg.extend([
            f'<path stroke="#33466a" d="M80 {y}H800 M{x} 90V360"/>',
            f'<text x="{x}" y="384" text-anchor="middle">{20*j}</text>',
            f'<text x="63" y="{y+5}" text-anchor="end">{20*j}</text>',
        ])
    for i, (p, color) in enumerate(zip(REFERENCIAS, ["#93b6ff", "#ffb273", "#c7b3ff"], strict=True)):
        pts = [(80 + 720*s.distancias/n, 360 - 270*s.recall) for s in series if s.p == p and s.n == n]
        puntos = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        svg.append(f'<text x="{490+110*i}" y="70" fill="{color}">● P = {p}</text>')
        svg.append(f'<polyline points="{puntos}" fill="none" stroke="{color}" stroke-width="2"/>')
        for x, y in pts:
            svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="{color}"/>')
    return "\n".join(svg + ["</g></svg>\n"])


def informe(motor, destino):
    with TemporaryDirectory() as temp:
        series, indices = evaluar(motor, Path(temp) / "muestra.txt")
    lineas = [
        "# Permutantes · calidad y costo", "",
        f"Cada fila resume {24*REPETICIONES} consultas medidas. El presupuesto completo reprodujo "
        "la lista ordenada del barrido en todos los tamaños y configuraciones.", "",
        "![Recall y evaluaciones de distancia](comparacion.svg)", "",
        "## Construcción", "",
        "Mediana de seis construcciones por combinación. Los KiB corresponden a los vectores persistentes.", "",
        "| N | P | Distancias | KiB | ms |", "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for n, p, m, ms in indices:
        lineas.append(f"| {n} | {p} | {m.distancias_construccion} | {m.bytes_indice/1024:.1f} | {ms:.4f} |")
    if sys.platform in ("linux", "darwin"):
        import resource
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        mib = rss / (1024 ** 2 if sys.platform == "darwin" else 1024)
        lineas.extend(["", f"Memoria residente máxima entre los procesos del motor · {mib:.2f} MiB."])
    lineas.extend(["", "## Consultas", "",
                   "P indica referencias y B candidatos. El barrido aparece con un guion en P. "
                   "Recall y distancias son medias. Vacías cuenta consultas sin referencia, excluidas del recall. "
                   "Cada consulta por permutantes compara N permutaciones además de calcular las distancias indicadas.", "",
                   "| N | P | B | Recall@5 | Vacías | Distancias | p50 ms | p95 ms |",
                   "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for s in series:
        lineas.append(f"| {s.n} | {s.p or '—'} | {s.b} | {s.recall:.4f} | {s.vacias} | "
                      f"{s.distancias:.1f} | {s.p50:.4f} | {s.p95:.4f} |")
    destino.mkdir(exist_ok=True, parents=True)
    (destino / "informe.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    (destino / "comparacion.svg").write_text(grafica(series), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    informe(args.motor, args.destino)
