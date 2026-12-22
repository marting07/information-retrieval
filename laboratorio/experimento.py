"""Genera el informe de la fase 1 con texto sintético. Solo biblioteca estándar."""

import argparse
import math
import random
import sys
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from laboratorio.buscar import buscar

TAMANOS = (256, 1024, 4096, 16384)
MODOS = (("radio", 1), ("knn", 5))
SEMILLA = 1729
REPETICIONES = 5


def medir(motor: Path, archivo: Path):
    rng = random.Random(SEMILLA)
    palabras = ["".join(rng.choices("abcdefghijklmnñopqrstuvwxyz", k=8))
                for _ in range(max(TAMANOS))]
    consultas = [p[:-1] + "0" for p in palabras[:24]]
    lote = consultas * (1 + REPETICIONES)
    for n in TAMANOS:
        archivo.write_text("\n".join(palabras[:n]) + "\n", encoding="utf-8")
        for modo, valor in MODOS:
            respuestas = buscar(motor, archivo, modo, valor, lote)
            for i, r in enumerate(respuestas):
                base = respuestas[i % len(consultas)]
                if r.evaluaciones != n or r.vecinos != base.vecinos:
                    raise ValueError("Conteo o resultados inestables")
                if not r.vecinos or r.vecinos[0].distancia != 1:
                    raise ValueError("Falta el vecino conocido a distancia 1")
                if modo == "knn" and len(r.vecinos) != valor:
                    raise ValueError("Cantidad inesperada de vecinos")
            tiempos = sorted(r.tiempo_ns for r in respuestas[len(consultas):])
            p95 = tiempos[math.ceil(0.95 * len(tiempos)) - 1]
            yield n, modo, respuestas[0].carga_ns / 1e6, median(tiempos) / 1e6, p95 / 1e6


def grafica(filas):
    escala = 505 / max(fila[3] for fila in filas)
    partes = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 418">',
              '<title>Latencia mediana de búsqueda exhaustiva en milisegundos</title>',
              '<rect width="820" height="418" fill="#fff"/>',
              '<g font-family="sans-serif" font-size="15" fill="#152e47">',
              '<text x="24" y="32" font-size="21" font-weight="bold">Latencia mediana por consulta · ms</text>',
              '<text x="24" y="60">Palabras de 8 caracteres · 120 observaciones por serie</text>']
    for i, (n, modo, _, latencia, _) in enumerate(filas):
        y = 94 + (i // 2) * 80 + (i % 2) * 28
        color, etiqueta = ("#006c65", "Radio 1") if modo == "radio" else ("#394eaa", "5-NN")
        if i % 2 == 0:
            partes.append(f'<text x="24" y="{y+14}" font-weight="bold">{n}</text>')
        ancho = escala * latencia
        partes.extend([
            f'<text x="160" y="{y}" text-anchor="end" fill="{color}">{etiqueta}</text>',
            f'<rect x="177" y="{y-13}" width="{ancho:.2f}" height="16" fill="{color}"/>',
            f'<text x="{187+ancho:.2f}" y="{y}">{latencia:.4f}</text>',
        ])
    return "\n".join(partes + ["</g></svg>\n"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        filas = list(medir(args.motor, Path(temp) / "sintetico.txt"))
    lineas = [
        "# Búsqueda exhaustiva en palabras sintéticas",
        "",
        f"Semilla {SEMILLA}. Cada fila resume {24 * REPETICIONES} observaciones en milisegundos.",
        "Cada consulta evaluó exactamente tantas distancias como palabras había.",
        "",
        "| Palabras | Consulta | Carga (ms) | Mediana (ms) | p95 (ms) |",
        "| ---: | :--- | ---: | ---: | ---: |",
    ]
    for n, modo, carga, mediana, p95 in filas:
        etiqueta = "Radio 1" if modo == "radio" else "5-NN"
        lineas.append(f"| {n} | {etiqueta} | {carga:.4f} | {mediana:.4f} | {p95:.4f} |")
    if sys.platform in ("darwin", "linux"):
        import resource
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        mib = rss / (1024 ** 2 if sys.platform == "darwin" else 1024)
        lineas.extend(["", f"Máximo de memoria residente de los procesos del motor · {mib:.2f} MiB."])
    lineas.extend(["", "![Latencias medianas por tamaño y modo](latencia.svg)", ""])
    args.destino.mkdir(parents=True, exist_ok=True)
    (args.destino / "latencia.svg").write_text(grafica(filas), encoding="utf-8")
    (args.destino / "informe.md").write_text("\n".join(lineas), encoding="utf-8")


if __name__ == "__main__":
    main()
