"""Estudia cómo se reparten las distancias y qué poda permite ese reparto."""

import argparse
import random
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from laboratorio.buscar import buscar
from laboratorio.corpus import externo
from laboratorio.escala import Plan, preparar

TAMANOS = (10_000, 100_000, 1_000_000)
RADIOS = (1, 2, 3)
PIVOTES = (1, 4, 16, 24)
TODO = 1_000_000  # radio mayor que cualquier distancia


def tabla(motor, ruta, consultas):
    """Una fila por consulta con su distancia a cada línea del diccionario."""
    filas = []
    for r in buscar(motor, ruta, "radio", TODO, consultas):
        fila = [0] * len(r.vecinos)
        for v in r.vecinos:
            fila[v.id - 1] = v.distancia
        filas.append(fila)
    return filas


def resumir(cuenta):
    """Media, desviación y dimensión intrínseca μ² / 2σ² de Chávez y otros."""
    total = sum(cuenta.values())
    media = sum(d * c for d, c in cuenta.items()) / total
    varianza = sum(c * (d - media) ** 2 for d, c in cuenta.items()) / total
    return media, varianza**0.5, media**2 / (2 * varianza) if varianza else float("inf")


def supervivientes(firmas, a_palabras):
    """Por consulta, cuántas palabras no descartan los primeros pivotes.

    Cada conjunto de palabras es un entero con un bit por palabra; así la
    intersección entre pivotes es una sola operación.
    """
    grupos = []
    for fila in a_palabras:
        bits = {}
        for d in set(fila):
            bits[d] = int("".join("1" if x == d else "0" for x in fila), 2)
        grupos.append(bits)
    cercanas = [{(a, r): sum(b for d, b in bits.items() if abs(a - d) <= r)
                 for a in {f[j] for f in firmas} for r in RADIOS}
                for j, bits in enumerate(grupos)]
    resultado = []
    for firma in firmas:
        fila = {}
        for r in RADIOS:
            quedan = -1
            for j, a in enumerate(firma):
                quedan &= cercanas[j][a, r]
                if j + 1 in PIVOTES:
                    fila[j + 1, r] = quedan.bit_count()
        resultado.append(fila)
    return resultado


def medir(motor, carpeta, palabras, consultas, *, muestra, semilla):
    """Compara consultas y palabras tomadas al azar contra una misma muestra."""
    elegidas = random.Random(semilla).sample(palabras, muestra + max(PIVOTES))
    pivotes, resto = elegidas[:max(PIVOTES)], elegidas[max(PIVOTES):]
    ruta = Path(carpeta) / "muestra.txt"
    ruta.write_text("\n".join(resto + pivotes) + "\n", encoding="utf-8", newline="\n")
    filas = tabla(motor, ruta, consultas + pivotes)
    cuentas = [Counter(f[:muestra]) for f in filas]
    quedan = supervivientes([f[muestra:] for f in filas[:len(consultas)]],
                            [f[:muestra] for f in filas[len(consultas):]])
    largos = Counter(map(len, resto))

    def grupo(indices):
        cuenta = sum((cuentas[i] for i in indices), Counter())
        pares = muestra * len(indices)
        media, desviacion, rho = resumir(cuenta)
        return dict(
            consultas=len(indices), media=media, desviacion=desviacion, rho=rho,
            histograma=[100 * cuenta[d] / pares for d in range(max(cuenta) + 1)],
            longitud={r: 100 * sum(c for i in indices for n, c in largos.items()
                                   if abs(len(consultas[i]) - n) <= r) / pares for r in RADIOS},
            quedan={k: 100 * sum(quedan[i][k] for i in indices) / pares for k in quedan[0]},
        )

    por_largo = {}
    for i, q in enumerate(consultas):
        por_largo.setdefault(len(q), []).append(i)
    return dict(
        todas=grupo(range(len(consultas))),
        largos={n: grupo(ids) for n, ids in sorted(por_largo.items())},
        azar=resumir(sum(cuentas[len(consultas):], Counter())),
    )


def informe(resultados, muestra):
    def fila(*celdas):
        return "| " + " | ".join(map(str, celdas)) + " |"

    lineas = ["# Distribución de distancias", "",
              f"Cada fila compara las consultas con {muestra} palabras tomadas al azar del vocabulario.", "",
              "| N | Idioma | Media | Desviación | Dimensión ρ | ρ entre palabras |",
              "| ---: | --- | ---: | ---: | ---: | ---: |"]
    for (n, idioma), r in resultados.items():
        t = r["todas"]
        lineas.append(fila(n, idioma, f"{t['media']:.2f}", f"{t['desviacion']:.2f}",
                           f"{t['rho']:.2f}", f"{r['azar'][2]:.2f}"))
    lineas += ["", "## Palabras que quedan por medir", "",
               "Porcentaje que no descartan la longitud ni los pivotes, cada criterio por separado.", "",
               "| N | Idioma | Radio | Longitud | " + " | ".join(f"{h} pivotes" if h > 1 else "1 pivote" for h in PIVOTES) + " |",
               "| ---: | --- | ---: | ---: |" + " ---: |" * len(PIVOTES)]
    for (n, idioma), r in resultados.items():
        t = r["todas"]
        for radio in RADIOS:
            lineas.append(fila(n, idioma, radio, f"{t['longitud'][radio]:.1f}",
                               *(f"{t['quedan'][h, radio]:.2f}" for h in PIVOTES)))
    mayor = max(n for n, _ in resultados)
    lineas += ["", f"## Por longitud de la consulta, N = {mayor}", "",
               "Las tres últimas columnas dan el porcentaje que queda con 24 pivotes.", "",
               "| Idioma | Letras | Consultas | Media | Desviación | ρ | Radio 1 | Radio 2 | Radio 3 |",
               "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for (n, idioma), r in resultados.items():
        if n == mayor:
            for largo, t in r["largos"].items():
                lineas.append(fila(idioma, largo, t["consultas"], f"{t['media']:.2f}", f"{t['desviacion']:.2f}",
                                   f"{t['rho']:.2f}", *(f"{t['quedan'][24, x]:.2f}" for x in RADIOS)))
    lineas += ["", f"## Histograma, N = {mayor}", "", "Porcentaje de pares a cada distancia.", ""]
    series = {i: r["todas"]["histograma"] for (n, i), r in resultados.items() if n == mayor}
    lineas += ["| Distancia | " + " | ".join(series) + " |", "| ---: |" + " ---: |" * len(series)]
    for d in range(max(map(len, series.values()))):
        lineas.append(fila(d, *(f"{h[d]:.3f}" if d < len(h) else "0.000" for h in series.values())))
    return "\n".join(lineas) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("salida", type=Path, help="Archivo Markdown con los agregados")
    parser.add_argument("--muestra", type=int, default=5000)
    parser.add_argument("--consultas", type=int, default=300)
    parser.add_argument("--semilla", type=int, default=1729)
    args = parser.parse_args()
    try:
        datos = externo(args.corpus)
        corpus = preparar(datos, Plan())
        resultados = {}
        with TemporaryDirectory(dir=datos) as carpeta:
            for n in TAMANOS:
                for idioma, (palabras, _, lote) in corpus.items():
                    resultados[n, idioma] = medir(
                        args.motor, carpeta, palabras[:n], lote[:args.consultas],
                        muestra=args.muestra, semilla=args.semilla)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(informe(resultados, args.muestra), encoding="utf-8")


if __name__ == "__main__":
    main()
