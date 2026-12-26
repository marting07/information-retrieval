"""Mide la detección de copias y ediciones con versiones alteradas de párrafos reales."""

import argparse
import csv
import io
import subprocess
from collections import Counter, namedtuple
from math import comb
from pathlib import Path
from random import Random
from tempfile import NamedTemporaryFile

from laboratorio.corpus import externo
from laboratorio.documentos import obtener
from laboratorio.parecidos import de_messirve, de_preguntas

CABECERA = ("first_id,second_id,jaccard,copy,elapsed_ns,visited,candidates,"
            "build_ns,index_bytes,documents,shingles,postings").split(",")
UMBRALES = (0.3, 0.5, 0.7)
# Proporción de palabras alteradas. «Reordenada» conserva las oraciones y cambia su orden.
VERSIONES = {"Copia": 0, "5 %": 0.05, "10 %": 0.1, "20 %": 0.2, "40 %": 0.4, "Reordenada": None}
Medida = namedtuple("Medida", "tiempo_ns recorridas candidatas construccion_ns bytes_indice total secuencias entradas")


def detectar(motor, ruta, ancho, umbral):
    """Parejas {(línea, línea): (Jaccard, copia)} y las medidas del lote."""
    proceso = subprocess.run([str(motor.resolve()), "copias", str(ancho), str(umbral), str(ruta)],
                             capture_output=True, check=True)
    filas = csv.reader(io.StringIO(proceso.stdout.decode()), strict=True)
    if next(filas, None) != CABECERA:
        raise ValueError("Cabecera inesperada")
    parejas, medida = {}, None
    for a, b, jaccard, copia, *resto in filas:
        medida = Medida(*map(int, resto))
        if int(a):
            parejas[int(a), int(b)] = float(jaccard), copia == "1"
    if medida is None:
        raise ValueError("Falta la medida")
    return parejas, medida


def alterar(texto, proporcion, vocabulario, azar):
    """Una versión del texto. Con proporción 0 solo cambian mayúsculas y puntuación."""
    if proporcion is None:
        oraciones = [o.strip(" .") for o in texto.split(". ")]
        return ". ".join(oraciones[1:] + oraciones[:1]) + "."
    if not proporcion:
        return texto.upper().replace(",", ";")
    palabras = []
    for palabra in texto.split():
        cambio = azar.choice(("quitar", "sustituir", "agregar")) if azar.random() < proporcion else None
        if cambio != "quitar":
            palabras.append(azar.choice(vocabulario) if cambio == "sustituir" else palabra)
        if cambio == "agregar":
            palabras.append(azar.choice(vocabulario))
    return " ".join(palabras)


def evaluar(motor, directorio, nombre, pares, anchos, cuantos, semilla):
    """Filas de hallazgos por ancho y umbral, y filas de costo por ancho."""
    azar = Random(semilla)
    textos, articulos = list(pares), list(pares.values())
    # Con dos oraciones o más el reordenamiento cambia el texto.
    posibles = [i for i, t in enumerate(textos) if len(t.split()) >= 40 and ". " in t]
    elegidos = azar.sample(posibles, min(cuantos, len(posibles)))
    vocabulario = [p for i in elegidos for p in textos[i].split()]
    plantadas = {}
    documentos = list(textos)
    for version, proporcion in VERSIONES.items():
        for i in elegidos:
            documentos.append(alterar(textos[i], proporcion, vocabulario, azar))
            plantadas[i + 1, len(documentos)] = version
    mismo_tema = sum(comb(n, 2) for n in Counter(articulos).values())
    hallazgos, costos = [], []
    with NamedTemporaryFile(dir=directorio, suffix=".txt") as archivo:
        archivo.write(("\n".join(documentos) + "\n").encode())
        archivo.flush()
        for ancho in anchos:
            parejas, m = detectar(motor, Path(archivo.name), ancho, UMBRALES[0])
            for umbral in UMBRALES:
                sobre = [p for p, (j, _) in parejas.items() if j >= umbral]
                vistas = Counter(plantadas[p] for p in sobre if p in plantadas)
                originales = [(a, b) for a, b in sobre if b <= len(textos)]
                tema = sum(articulos[a - 1] == articulos[b - 1] for a, b in originales)
                hallazgos.append(f"| {nombre} | {ancho} | {umbral} | "
                                 + " | ".join(f"{100 * vistas[v] / len(elegidos):.1f} %" for v in VERSIONES)
                                 + f" | {tema} de {mismo_tema} | {len(originales) - tema} |")
            costos.append(f"| {nombre} | {ancho} | {m.total} | {m.secuencias} | {m.candidatas} "
                          f"| {m.construccion_ns / 1e9:.2f} | {m.tiempo_ns / 1e9:.2f} | {m.bytes_indice / 2**20:.0f} |")
    return hallazgos, costos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("datos", type=Path, help="Directorio de las colecciones, fuera del repositorio")
    parser.add_argument("salida", type=Path, help="Archivo Markdown con los agregados")
    parser.add_argument("--descargar", action="store_true")
    parser.add_argument("--textos", type=int, default=1000, help="Párrafos con versiones alteradas")
    parser.add_argument("--semilla", type=int, default=1729)
    args = parser.parse_args()
    try:
        datos = externo(args.datos)
        datos.mkdir(parents=True, exist_ok=True)

        def rutas(*nombres):
            return [obtener(datos, n, args.descargar) for n in nombres]
        partes = [
            ("SQuAD, inglés", de_preguntas(*rutas("squad-dev.json", "squad-train.json")), (1, 3, 5, 8)),
            # Con W = 1 casi todas las parejas de 160 mil documentos comparten alguna palabra.
            ("MessIRve, español",
             de_messirve(*rutas(*(f"messirve-{p}.parquet" for p in ("mx", "test", "train")))), (3, 5, 8)),
        ]
        informes = [evaluar(args.motor, datos, *parte, args.textos, args.semilla) for parte in partes]
    except (ValueError, OSError, ImportError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text("\n".join([
        "# Copias y ediciones · resultados", "", "## Versiones encontradas", "",
        "| Colección | W | Umbral | " + " | ".join(VERSIONES)
        + " | Parejas originales del mismo artículo | Otras parejas originales |",
        "| --- |" + " ---: |" * (len(VERSIONES) + 4), *(f for h, _ in informes for f in h),
        "", "## Costo de comparar todo", "",
        "| Colección | W | Documentos | Secuencias | Parejas candidatas | Construcción s | Comparación s | MiB |",
        "| --- |" + " ---: |" * 7, *(f for _, c in informes for f in c)]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
