"""Mide el efecto de la altura con el mismo corpus y protocolo de la fase 2b."""

import argparse
import sys
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from laboratorio.experimento import REPETICIONES, TAMANOS
from laboratorio.experimento_bkt import MODOS, muestras
from laboratorio.experimento_fqt import medir

METODOS = {
    "Barrido": {},
    "FQT B=4": {"fqt": 4},
    **{f"FHFQT H={h}": {"fhfqt": h} for h in (1, 4, 8, 16)},
}


def grafica(series):
    arboles = series[1:]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 380">',
        '<title>Control de radio 1. Candidatos en hojas y latencia de consulta</title>',
        '<rect width="920" height="380" fill="#f5f7fb"/>',
        '<g fill="#101d34" font-family="Arial,sans-serif" font-size="15">',
        f'<text x="25" y="37" font-size="21" font-weight="bold">Radio 1 · {max(TAMANOS)} palabras · control</text>',
    ]
    for x, titulo, valores, formato in [
        (166, "Candidatos en hojas · media", [s.candidatos for s in arboles], ".1f"),
        (548, "Latencia en ms · mediana", [s.p50 for s in arboles], ".4f"),
    ]:
        svg.append(f'<text x="{x}" y="78">{titulo}</text>')
        escala = 256 / (max(valores) or 1)
        for i, (s, valor) in enumerate(zip(arboles, valores, strict=True)):
            y = 111 + 48 * i
            if x == 166:
                svg.append(f'<text x="25" y="{y+6}">{s.metodo}</text>')
            color = "#305ee5" if i else "#485970"
            svg.append(f'<rect x="{x}" y="{y-10}" width="{valor*escala:.2f}" height="20" fill="{color}"/>')
            svg.append(f'<text x="{x+valor*escala+8:.2f}" y="{y+6}">{valor:{formato}}</text>')
    svg.append(f'<text x="25" y="357">Barrido · {series[0].distancias:.0f} distancias y {series[0].p50:.4f} ms de mediana</text>')
    return "\n".join(svg + ["</g></svg>\n"])


def informe(motor, ruta, destino):
    filas = []
    construccion = {}
    turno = 0
    for i, (n, consultas) in enumerate(muestras(ruta)):
        muestra = "Inicial" if i < len(TAMANOS) else "Control"
        for modo, valor in MODOS:
            series = list(medir(motor, ruta, consultas, turno, modo, valor, METODOS))
            turno += 1
            titulo = f"Radio {valor}" if modo == "radio" else f"{valor}-NN"
            if muestra == "Control" and (modo, valor) == ("radio", 1):
                control = series
            for s in series:
                arbol = s.indice
                if arbol and muestra == "Inicial":
                    construccion.setdefault((n, s.metodo), []).append(arbol)
                h = METODOS[s.metodo].get("fhfqt")
                if h is not None and (arbol.niveles != h or arbol.distancias_construccion != n * h):
                    raise ValueError("Altura o costo de construcción inesperados en la muestra sin duplicados")
                detalle = (f"{s.pivotes:.1f} | {s.candidatos:.1f} | {s.podas:.1f}"
                           if arbol else "— | — | —")
                filas.append(f"| {muestra} | {n} | {titulo} | {s.metodo} | {detalle} | "
                             f"{s.distancias:.1f} | {s.p50:.4f} | {s.p95:.4f} |")
    observaciones = len(consultas) * REPETICIONES
    lineas = [
        "# Efecto de la altura del FHFQT", "",
        f"Todos los índices coincidieron con el barrido en las {turno * observaciones} consultas "
        f"medidas por método. Cada serie incluye {observaciones} observaciones tras el calentamiento.", "",
        "![Candidatos y latencia con radio 1](comparacion.svg)", "",
        "## Construcción", "",
        "Se informa la mediana de cuatro construcciones por tamaño y método. "
        "Los KiB corresponden a los vectores persistentes del índice.", "",
        "| N | Método | Niveles | Nodos | Distancias | KiB | ms |",
        "| ---: | :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for (n, nombre), ms in construccion.items():
        m = ms[0]
        tiempo = median(x.construccion_ns for x in ms) / 1e6
        lineas.append(f"| {n} | {nombre} | {m.niveles} | {m.nodos} | {m.distancias_construccion} | "
                      f"{m.bytes_indice/1024:.1f} | {tiempo:.4f} |")
    if sys.platform in ("linux", "darwin"):
        import resource
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        mib = rss / (1024 ** 2 if sys.platform == "darwin" else 1024)
        lineas.extend(["", f"Memoria residente máxima entre procesos de búsqueda · {mib:.2f} MiB."])
    lineas.extend(["", "## Consultas", "",
                   "Medias por consulta de pivotes evaluados, candidatos distintos en hojas "
                   "(incluidas lecturas de caché), ramas descartadas y distancias calculadas. "
                   "Los tiempos son percentiles en ms.", "",
                   "| Serie | N | Consulta | Método | Pivotes | Candidatos | Podas | Distancias | p50 | p95 |",
                   "| :--- | ---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |", *filas])
    destino.mkdir(exist_ok=True, parents=True)
    (destino / "informe.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    (destino / "comparacion.svg").write_text(grafica(control), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        informe(args.motor, Path(temp) / "muestra.txt", args.destino)
