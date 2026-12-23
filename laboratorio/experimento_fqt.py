"""Compara barrido, BKT y FQT sin alterar las consultas de la fase 2a."""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

from laboratorio.buscar import MedidasBKT, MedidasFQT, buscar
from laboratorio.experimento import REPETICIONES, TAMANOS
from laboratorio.experimento_bkt import MODOS, latencia, muestras

METODOS = {
    "Barrido": {},
    "BKT": {"bkt": True},
    "FQT 1": {"fqt": 1},
    "FQT 4": {"fqt": 4},
    "FQT 16": {"fqt": 16},
}


@dataclass(frozen=True)
class Serie:
    metodo: str
    distancias: float
    p50: float
    p95: float
    indice: MedidasBKT | MedidasFQT | None
    pivotes: float
    reutilizaciones: float
    hojas: float
    candidatos: float
    podas: float


def medir(motor, ruta, consultas, turno, modo, valor, metodos=METODOS):
    lote = consultas * (1 + REPETICIONES)
    nombres = list(metodos)
    inicio = turno % len(nombres)
    datos = {}
    for nombre in nombres[inicio:] + nombres[:inicio]:
        datos[nombre] = buscar(motor, ruta, modo, valor, lote, **metodos[nombre])
    for nombre in nombres:
        filas = datos[nombre]
        for ref, r in zip(datos["Barrido"], filas, strict=True):
            if r.vecinos != ref.vecinos or r.evaluaciones > ref.evaluaciones:
                raise ValueError(f"Discrepancia en {nombre} para {modo} {valor}")
        medidas = filas[len(consultas):]
        fqt = [r.fqt for r in medidas if r.fqt is not None]
        yield Serie(
            nombre, mean(r.evaluaciones for r in medidas), *latencia(medidas),
            medidas[0].bkt or medidas[0].fqt,
            mean(m.evaluaciones_pivote for m in fqt) if fqt else 0,
            mean(m.usos_cache_nivel for m in fqt) if fqt else 0,
            mean(m.evaluaciones_hoja for m in fqt) if fqt else 0,
            mean(m.candidatos_hoja for m in fqt) if fqt else 0,
            mean(m.ramas_podadas for m in fqt) if fqt else 0,
        )


def grafica(series):
    ancho_d = 233 / max(s.distancias for s in series)
    ancho_t = 233 / max(s.p50 for s in series)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 908 412">',
        '<title>Evaluaciones medias y mediana de latencia con radio 1</title>',
        '<rect width="908" height="412" fill="#fff"/>',
        '<g font-family="sans-serif" font-size="15" fill="#183349">',
        f'<text x="28" y="42" font-weight="bold" font-size="23">Radio 1 · {max(TAMANOS)} palabras · muestra de control</text>',
        '<text x="28" y="72">El número junto a FQT indica la capacidad de cada hoja.</text>',
        '<text x="154" y="118" font-weight="bold">Distancias por consulta · media</text>',
        '<text x="542" y="118" font-weight="bold">Latencia · mediana en ms</text>',
    ]
    for i, s in enumerate(series):
        y = 158 + i * 51
        color = ["#607183", "#4459ac", "#087367", "#087367", "#087367"][i]
        svg.append(f'<text x="28" y="{y+5}">{s.metodo}</text>')
        for x, w, etiqueta in [(154, ancho_d*s.distancias, f"{s.distancias:.1f}"),
                               (542, ancho_t*s.p50, f"{s.p50:.4f}")]:
            svg.extend([
                f'<rect x="{x}" y="{y-10}" width="{w:.2f}" height="20" fill="{color}"/>',
                f'<text x="{x+w+10:.2f}" y="{y+5}">{etiqueta}</text>',
            ])
    return "\n".join(svg + ["</g></svg>\n"])


def informe(motor, ruta, destino):
    origen = []
    control = []
    construccion = []
    turno = 0
    for i, (n, consultas) in enumerate(muestras(ruta)):
        bloque = origen if i < len(TAMANOS) else control
        for modo, valor in MODOS:
            series = list(medir(motor, ruta, consultas, turno, modo, valor))
            turno += 1
            titulo = f"Radio {valor}" if modo == "radio" else f"{valor}-NN"
            bloque.append((n, titulo, series))
            if bloque is origen:
                construccion.extend((n, s.metodo, s.indice) for s in series if s.indice)
    conteo = turno * len(consultas) * REPETICIONES
    lineas = [
        "# FQT frente al BKT y al recorrido exhaustivo", "",
        f"Los cuatro índices devolvieron la misma lista ordenada que el barrido en las {conteo} "
        "consultas medidas por método. Cada serie contiene 120 observaciones sin calentamiento.", "",
        "![Mediciones con radio 1 en el control](comparacion.svg)", "",
        "Las columnas de distancias son medias por consulta. Los tiempos son medianas en ms. "
        "La cifra junto a FQT indica cuántas cadenas distintas admite cada hoja.",
    ]
    for titulo, bloque in [("Serie de la fase 1", origen), ("Control fuera del prefijo", control)]:
        lineas.extend(["", f"## {titulo}", "", "| N | Consulta | Barrido | BKT | FQT 1 | FQT 4 | FQT 16 |",
                       "| ---: | :--- | ---: | ---: | ---: | ---: | ---: |"])
        for n, modo, series in bloque:
            valores = " | ".join(f"{s.distancias:.1f} / {s.p50:.4f}" for s in series)
            lineas.append(f"| {n} | {modo} | {valores} |")
    lineas.extend(["", "Cada celda de método muestra **distancias / mediana en ms**.",
                   "", "## Construcción", "",
                   "Medianas de cuatro construcciones por tamaño, sin el control. "
                   "El índice excluye el diccionario y los temporales.", "",
                   "| N | Método | Nodos | Pivotes por ruta máxima | Distancias | ms | KiB |",
                   "| ---: | :--- | ---: | ---: | ---: | ---: | ---: |"])
    for n in TAMANOS:
        for nombre in list(METODOS)[1:]:
            ms = [m for filas, tipo, m in construccion if filas == n and tipo == nombre]
            m = ms[0]
            niveles = m.niveles if isinstance(m, MedidasFQT) else "—"
            tiempo = median(x.construccion_ns for x in ms) / 1e6
            lineas.append(f"| {n} | {nombre} | {m.nodos} | {niveles} | "
                          f"{m.distancias_construccion} | {tiempo:.4f} | {m.bytes_indice/1024:.1f} |")
    if sys.platform in ("linux", "darwin"):
        import resource
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        mib = rss / (1024 ** 2 if sys.platform == "darwin" else 1024)
        lineas.extend(["", f"Memoria residente máxima entre todos los procesos de búsqueda · {mib:.2f} MiB."])
    lineas.extend(["", "## Desglose de consultas", "",
                   "Pivotes y hojas indican evaluaciones reales. Reusos cuenta las lecturas "
                   "de la caché entre nodos internos del mismo nivel. El redondeo afecta a las sumas.", "",
                   "| Serie | N | Consulta | Método | Pivotes | Reusos | Hojas | p50 ms | p95 ms |",
                   "| :--- | ---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: |"])
    for etiqueta, bloque in [("Inicial", origen), ("Control", control)]:
        for n, modo, series in bloque:
            for s in series:
                detalle = (f"{s.pivotes:.1f} | {s.reutilizaciones:.1f} | {s.hojas:.1f}"
                           if isinstance(s.indice, MedidasFQT) else "— | — | —")
                lineas.append(f"| {etiqueta} | {n} | {modo} | {s.metodo} | {detalle} | "
                              f"{s.p50:.4f} | {s.p95:.4f} |")
    destino.mkdir(exist_ok=True, parents=True)
    (destino / "informe.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    radio_uno = next(series for _, modo, series in control if modo == "Radio 1")
    (destino / "comparacion.svg").write_text(grafica(radio_uno), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        informe(args.motor, Path(temp) / "muestra.txt", args.destino)
