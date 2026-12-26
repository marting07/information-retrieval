"""Compara el kd-tree con el barrido y mide qué se pierde al reducir los documentos a pocas dimensiones."""

import argparse
import csv
import io
import subprocess
from collections import namedtuple
from pathlib import Path
from random import Random
from statistics import fmean, median
from tempfile import NamedTemporaryFile

from laboratorio.corpus import externo
from laboratorio.documentos import buscar, obtener
from laboratorio.parecidos import de_messirve, de_preguntas

CABECERA = ("query_id,rank,doc_id,distance,elapsed_ns,evaluations,"
            "build_ns,index_bytes,documents,vectors,nodes").split(",")
DIMENSIONES = (2, 4, 8, 16, 32, 64)
PROYECCIONES = {"terminos": "Términos", "dispersion": "Dispersión"}
K = 10
Vecinos = namedtuple("Vecinos", "documentos tiempo_ns evaluaciones construccion_ns bytes_indice total vectores nodos")


def vecinos(motor, ruta, metodo, proyeccion, dimensiones, k, lineas):
    """Una respuesta por línea, con pares de línea vecina y distancia."""
    proceso = subprocess.run(
        [str(motor.resolve()), "vectores", metodo, proyeccion, str(dimensiones), str(k), str(ruta)],
        input="".join(f"{i}\n" for i in lineas).encode(), capture_output=True, check=True)
    filas = csv.reader(io.StringIO(proceso.stdout.decode()), strict=True)
    if next(filas, None) != CABECERA:
        raise ValueError("Cabecera inesperada")
    listas, medidas = [[] for _ in lineas], [None] * len(lineas)
    for q, rango, documento, distancia, *resto in filas:
        i = int(q) - 1
        medidas[i] = tuple(map(int, resto))
        if int(rango):
            listas[i].append((int(documento), float(distancia)))
    if None in medidas:
        raise ValueError("Faltan consultas")
    return [Vecinos(tuple(d), *m) for d, m in zip(listas, medidas, strict=True)]


def recall(exactos, encontrados):
    """Parte de los vecinos del vector completo que se conserva. Sin vecinos no hay nada que perder."""
    ids = {d for d, _ in exactos}
    return len(ids & {d for d, _ in encontrados}) / len(ids) if ids else 1


def evaluar(motor, directorio, nombre, textos, cuantas, semilla):
    lineas = sorted(Random(semilla).sample(range(1, len(textos) + 1), min(cuantas, len(textos))))
    filas = []
    with NamedTemporaryFile(dir=directorio, suffix=".txt") as archivo:
        archivo.write(("\n".join(textos) + "\n").encode())
        archivo.flush()
        ruta = Path(archivo.name)
        completos = buscar(motor, ruta, None, K, list(map(str, lineas)))
        coseno = median(x.tiempo_ns for x in completos) / 1e6
        for proyeccion, titulo in PROYECCIONES.items():
            for d in DIMENSIONES:
                barrido, arbol = (vecinos(motor, ruta, m, proyeccion, d, K, lineas) for m in ("barrido", "kdtree"))
                if [x.documentos for x in barrido] != [x.documentos for x in arbol]:
                    raise ValueError("El kd-tree no coincide con el barrido")
                # Una consulta sin vector no recorre nada y no informa sobre la poda.
                con_vector = [i for i, x in enumerate(barrido) if x.evaluaciones]
                calidad = fmean(recall(c.documentos, x.documentos) for c, x in zip(completos, arbol, strict=True))
                parte = fmean(arbol[i].evaluaciones / barrido[i].evaluaciones for i in con_vector)
                tiempos = [median(r[i].tiempo_ns for i in con_vector) / 1e6 for r in (barrido, arbol)]
                filas.append(f"| {nombre} | {titulo} | {d} | {100 * arbol[0].vectores / len(textos):.1f} % "
                             f"| {100 * parte:.2f} % | {tiempos[0]:.3f} | {tiempos[1]:.3f} "
                             f"| {100 * calidad:.1f} % | {arbol[0].construccion_ns / 1e6:.0f} |")
    return filas, f"| {nombre} | {len(textos)} | {len(lineas)} | {coseno:.3f} |"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("datos", type=Path, help="Directorio de las colecciones, fuera del repositorio")
    parser.add_argument("salida", type=Path, help="Archivo Markdown con los agregados")
    parser.add_argument("--descargar", action="store_true")
    parser.add_argument("--consultas", type=int, default=300)
    parser.add_argument("--semilla", type=int, default=1729)
    args = parser.parse_args()
    try:
        datos = externo(args.datos)
        datos.mkdir(parents=True, exist_ok=True)

        def rutas(*nombres):
            return [obtener(datos, n, args.descargar) for n in nombres]
        partes = [
            ("SQuAD, inglés", de_preguntas(*rutas("squad-dev.json", "squad-train.json"))),
            ("MessIRve, español", de_messirve(*rutas(*(f"messirve-{p}.parquet" for p in ("mx", "test", "train"))))),
        ]
        informes = [evaluar(args.motor, datos, nombre, list(pares), args.consultas, args.semilla)
                    for nombre, pares in partes]
    except (ValueError, OSError, ImportError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text("\n".join([
        "# kd-tree · resultados", "", "## Referencia: coseno con todos los términos", "",
        "| Colección | Documentos | Consultas | p50 ms |", "| --- | ---: | ---: | ---: |", *(r for _, r in informes),
        "", "## Vectores reducidos", "",
        "| Colección | Proyección | D | Documentos con vector | Distancias del kd-tree frente al barrido "
        "| Barrido p50 ms | kd-tree p50 ms | Vecinos conservados | Construcción ms |",
        "| --- | --- |" + " ---: |" * 7, *(f for filas, _ in informes for f in filas)]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
