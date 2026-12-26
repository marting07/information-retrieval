"""Compara MinHash y LSH con la búsqueda exacta de copias y ediciones."""

import argparse
import csv
import io
import subprocess
from collections import namedtuple
from pathlib import Path
from statistics import fmean
from tempfile import NamedTemporaryFile

from laboratorio.copias import UMBRALES, detectar
from laboratorio.corpus import externo
from laboratorio.documentos import obtener
from laboratorio.parecidos import de_messirve

CABECERA = "first_id,second_id,jaccard,copy,elapsed_ns,candidates,build_ns,index_bytes,documents".split(",")
ANCHOS = (3, 5)
FORMAS = ((16, 8), (32, 4), (40, 3), (64, 2))
# Forma con la que se mide el crecimiento.
ESCALA = (64, 2)
Medida = namedtuple("Medida", "tiempo_ns candidatas construccion_ns bytes_indice total")


def proponer(motor, ruta, ancho, umbral, bandas, filas):
    """Parejas {(línea, línea): Jaccard} que LSH propone y verifica, y las medidas del lote."""
    proceso = subprocess.run(
        [str(motor.resolve()), "minhash", *map(str, (ancho, umbral, bandas, filas, ruta))],
        capture_output=True, check=True)
    lector = csv.reader(io.StringIO(proceso.stdout.decode()), strict=True)
    if next(lector, None) != CABECERA:
        raise ValueError("Cabecera inesperada")
    parejas, medida = {}, None
    for a, b, jaccard, _, *resto in lector:
        medida = Medida(*map(int, resto))
        if int(a):
            parejas[int(a), int(b)] = float(jaccard)
    if medida is None:
        raise ValueError("Falta la medida")
    return parejas, medida


def esperado(jaccard, bandas, filas):
    """Probabilidad de que dos documentos coincidan en todas las filas de alguna banda."""
    return 1 - (1 - jaccard ** filas) ** bandas


def comparar(exactas, propuestas, bandas, filas):
    """Por umbral, parte recuperada y parte que predice la teoría."""
    if any(exactas.get(p) != j for p, j in propuestas.items()):
        raise ValueError("LSH devolvió una pareja que no está en la respuesta exacta")
    celdas = []
    for umbral in UMBRALES:
        ciertas = {p: j for p, j in exactas.items() if j >= umbral}
        if not ciertas:
            celdas.append("sin parejas")
            continue
        vistas = len(ciertas.keys() & propuestas.keys()) / len(ciertas)
        teoria = fmean(esperado(j, bandas, filas) for j in ciertas.values())
        celdas.append(f"{100 * vistas:.1f} % ({100 * teoria:.1f} %)")
    return celdas


def segundos(medida):
    construir, comparar_ = medida.construccion_ns / 1e9, medida.tiempo_ns / 1e9
    return f"{construir:.2f} | {comparar_:.2f} | {construir + comparar_:.2f}"


def evaluar(motor, directorio, textos):
    """Filas de recuperación y de crecimiento."""
    detalle, escala = [], []
    for total in (len(textos) // 4, len(textos) // 2, len(textos)):
        with NamedTemporaryFile(dir=directorio, suffix=".txt") as archivo:
            archivo.write(("\n".join(textos[:total]) + "\n").encode())
            archivo.flush()
            ruta = Path(archivo.name)
            for ancho in ANCHOS:
                parejas, m = detectar(motor, ruta, ancho, UMBRALES[0])
                exactas = {p: j for p, (j, _) in parejas.items()}
                fila = f"{m.candidatas} | {segundos(m)} | {m.bytes_indice / 2**20:.0f} |"
                escala.append(f"| {total} | {ancho} | Exacto | {len(exactas)} | {fila}")
                if total == len(textos):
                    detalle.append(f"| {ancho} | Exacto | " + "100 % | " * len(UMBRALES) + fila)
                for forma in FORMAS if total == len(textos) else (ESCALA,):
                    propuestas, m = proponer(motor, ruta, ancho, UMBRALES[0], *forma)
                    celdas = comparar(exactas, propuestas, *forma)
                    fila = f"{m.candidatas} | {segundos(m)} | {m.bytes_indice / 2**20:.0f} |"
                    if total == len(textos):
                        detalle.append(f"| {ancho} | {forma[0]} × {forma[1]} | " + " | ".join(celdas) + " | " + fila)
                    if forma == ESCALA:
                        escala.append(f"| {total} | {ancho} | {forma[0]} × {forma[1]} | {len(propuestas)} | {fila}")
    return detalle, escala


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("datos", type=Path, help="Directorio de las colecciones, fuera del repositorio")
    parser.add_argument("salida", type=Path, help="Archivo Markdown con los agregados")
    parser.add_argument("--descargar", action="store_true")
    args = parser.parse_args()
    try:
        datos = externo(args.datos)
        datos.mkdir(parents=True, exist_ok=True)
        rutas = [obtener(datos, f"messirve-{p}.parquet", args.descargar) for p in ("mx", "test", "train")]
        detalle, escala = evaluar(args.motor, datos, list(de_messirve(*rutas)))
    except (ValueError, OSError, ImportError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    costo = "Parejas verificadas | Construcción s | Comparación s | Total s | MiB |"
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text("\n".join([
        "# MinHash y LSH · resultados", "", "## Parejas recuperadas", "",
        "Entre paréntesis, lo que predice la teoría. En la fila exacta, «verificadas» son las que comparten alguna secuencia.", "",
        "| W | Bandas × filas | " + " | ".join(f"Jaccard ≥ {u}" for u in UMBRALES) + " | " + costo,
        "| ---: | --- |" + " ---: |" * (len(UMBRALES) + 5), *detalle,
        "", "## Crecimiento", "",
        f"| Documentos | W | Método | Parejas con Jaccard ≥ {UMBRALES[0]} | " + costo,
        "| ---: | ---: | --- |" + " ---: |" * 6, *escala]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
