"""Lectura de resultados sintéticos del ejecutable de Rust."""

import argparse
import csv
import io
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Resultado:
    query_id: str
    rank: int
    item_id: str
    distance: float
    elapsed_ns: int
    evaluations: int


def leer_csv(texto: str) -> list[Resultado]:
    filas = csv.reader(io.StringIO(texto, newline=""), strict=True)
    if next(filas, None) != list(Resultado.__annotations__):
        raise ValueError("Cabecera inesperada del motor")
    resultados = []
    for consulta, rango, objeto, distancia, tiempo, evaluaciones in filas:
        resultados.append(
            Resultado(consulta, int(rango), objeto, float(distancia),
                      int(tiempo), int(evaluaciones))
        )
    return resultados


def ejecutar(motor: Path, consultas: list[str]) -> list[Resultado]:
    proceso = subprocess.run(
        [str(motor.resolve()), "demo", *consultas],
        check=True, capture_output=True,
    )
    return leer_csv(proceso.stdout.decode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("ids", nargs="+", help="Identificadores sintéticos")
    args = parser.parse_args()
    for fila in ejecutar(args.motor, args.ids):
        print(fila)
