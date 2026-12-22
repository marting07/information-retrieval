"""Cliente de búsqueda exacta. La entrada contiene una consulta UTF-8 por línea."""

import argparse
import csv
import io
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

CABECERA = "query_id,rank,item_id,word,distance,elapsed_ns,evaluations,load_ns".split(",")


@dataclass(frozen=True)
class Vecino:
    id: int
    palabra: str
    distancia: int


@dataclass(frozen=True)
class Respuesta:
    vecinos: tuple[Vecino, ...]
    tiempo_ns: int
    evaluaciones: int
    carga_ns: int


def leer(texto: str, cantidad: int) -> list[Respuesta]:
    filas = csv.reader(io.StringIO(texto, newline=""), strict=True)
    if next(filas, None) != CABECERA:
        raise ValueError("Cabecera de búsqueda inesperada")
    lotes: list[list[Vecino]] = []
    medidas: list[tuple[int, int, int]] = []
    for q, pos, objeto, palabra, distancia, tiempo, conteo, carga in filas:
        consulta, rango = int(q), int(pos)
        valores = int(tiempo), int(conteo), int(carga)
        if consulta == len(lotes) + 1:
            lotes.append([])
            medidas.append(valores)
            if rango == 0 and not any((objeto, palabra, distancia)):
                continue
        elif not lotes or consulta != len(lotes) or not lotes[-1]:
            raise ValueError("Secuencia de consultas inválida")
        if rango != len(lotes[-1]) + 1 or valores != medidas[-1]:
            raise ValueError("Rango o mediciones inconsistentes")
        lotes[-1].append(Vecino(int(objeto), palabra, int(distancia)))
    if len(lotes) != cantidad:
        raise ValueError("Faltan consultas o hay resultados adicionales")
    return [Respuesta(tuple(v), *m) for v, m in zip(lotes, medidas, strict=True)]


def buscar(motor: Path, diccionario: Path, modo: str, valor: int,
           consultas: list[str]) -> list[Respuesta]:
    if modo not in ("radio", "knn") or valor < 0 or (modo == "knn" and valor == 0):
        raise ValueError("Se requiere radio ≥ 0 o k ≥ 1")
    if any("\n" in q or q.endswith("\r") for q in consultas):
        raise ValueError("Cada consulta debe ocupar una línea")
    entrada = "".join(q + "\n" for q in consultas).encode("utf-8")
    proceso = subprocess.run(
        [str(motor.resolve()), modo, str(valor), str(diccionario)],
        input=entrada, capture_output=True, check=True,
    )
    return leer(proceso.stdout.decode("utf-8"), len(consultas))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("diccionario", type=Path)
    parser.add_argument("modo", choices=("radio", "knn"))
    parser.add_argument("valor", type=int)
    args = parser.parse_args()
    try:
        if sys.stdin.isatty():
            consultas = [input("Palabra: ")]
        else:
            consultas = [
                linea.removesuffix(b"\r\n").removesuffix(b"\n").decode("utf-8")
                for linea in sys.stdin.buffer
            ]
        resultados = buscar(args.motor, args.diccionario, args.modo, args.valor, consultas)
    except (ValueError, EOFError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    for i, respuesta in enumerate(resultados, 1):
        print(f"Consulta {i} · {respuesta.evaluaciones} distancias · {respuesta.tiempo_ns} ns")
        if not respuesta.vecinos:
            print("  Sin coincidencias")
        for j, vecino in enumerate(respuesta.vecinos, 1):
            print(f"  {j}. {vecino.palabra!r}  d={vecino.distancia}  id={vecino.id}")


if __name__ == "__main__":
    main()
