"""Cliente de búsqueda exacta. La entrada contiene una consulta UTF-8 por línea."""

import argparse
import csv
import io
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

CABECERA = "query_id,rank,item_id,word,distance,elapsed_ns,evaluations,load_ns".split(",")
EXTRA_BKT = "build_ns,build_evaluations,nodes,index_bytes,pruned_branches".split(",")
EXTRA_FQT = (
    "build_ns,build_evaluations,nodes,index_bytes,levels,pruned_branches,"
    "pivot_evaluations,pivot_reuses,leaf_evaluations,leaf_reuses"
).split(",")


@dataclass(frozen=True)
class MedidasFQT:
    construccion_ns: int
    distancias_construccion: int
    nodos: int
    bytes_indice: int
    niveles: int
    ramas_podadas: int
    evaluaciones_pivote: int
    usos_cache_nivel: int
    evaluaciones_hoja: int
    usos_cache_hoja: int

    @property
    def candidatos_hoja(self) -> int:
        """Grupos distintos comprobados en hojas, incluidos los pivotes."""
        return self.evaluaciones_hoja + self.usos_cache_hoja


@dataclass(frozen=True)
class MedidasBKT:
    construccion_ns: int
    distancias_construccion: int
    nodos: int
    bytes_indice: int
    ramas_podadas: int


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
    bkt: MedidasBKT | None = None
    fqt: MedidasFQT | None = None


def leer(texto: str, cantidad: int, *, bkt: bool = False, fqt: bool = False) -> list[Respuesta]:
    filas = csv.reader(io.StringIO(texto, newline=""), strict=True)
    if bkt and fqt:
        raise ValueError("Elige un único índice")
    cabecera = CABECERA + (EXTRA_BKT if bkt else EXTRA_FQT if fqt else [])
    if next(filas, None) != cabecera:
        raise ValueError("Cabecera de búsqueda inesperada")
    lotes: list[list[Vecino]] = []
    medidas: list[tuple[int, int, int, MedidasBKT | None, MedidasFQT | None]] = []
    for fila in filas:
        if len(fila) != len(cabecera):
            raise ValueError("Número de columnas inesperado")
        q, pos, objeto, palabra, distancia, tiempo, conteo, carga, *extra = fila
        indice = MedidasBKT(*map(int, extra)) if bkt else None
        fijo = MedidasFQT(*map(int, extra)) if fqt else None
        if fijo and (fijo.evaluaciones_pivote > fijo.niveles or
                     fijo.evaluaciones_pivote + fijo.evaluaciones_hoja != int(conteo)):
            raise ValueError("Conteo de distancias del FQT inconsistente")
        consulta, rango = int(q), int(pos)
        valores = int(tiempo), int(conteo), int(carga), indice, fijo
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
           consultas: list[str], *, bkt: bool = False, fqt: int | None = None,
           fhfqt: int | None = None) -> list[Respuesta]:
    if modo not in ("radio", "knn") or valor < 0 or (modo == "knn" and valor == 0):
        raise ValueError("Se requiere radio ≥ 0 o k ≥ 1")
    if any("\n" in q or q.endswith("\r") for q in consultas):
        raise ValueError("Cada consulta debe ocupar una línea")
    entrada = "".join(q + "\n" for q in consultas).encode("utf-8")
    opciones = ["--bkt"] if bkt else []
    if sum((bkt, fqt is not None, fhfqt is not None)) > 1:
        raise ValueError("Elige un único índice")
    if fhfqt is not None:
        if fhfqt < 0:
            raise ValueError("El FHFQT requiere altura no negativa")
        opciones = ["--fhfqt", str(fhfqt)]
    elif fqt is not None:
        if fqt <= 0:
            raise ValueError("El FQT requiere capacidad positiva")
        opciones = ["--fqt", str(fqt)]
    proceso = subprocess.run(
        [str(motor.resolve()), *opciones, modo, str(valor), str(diccionario)],
        input=entrada, capture_output=True, check=True,
    )
    return leer(proceso.stdout.decode("utf-8"), len(consultas), bkt=bkt, fqt=fqt is not None or fhfqt is not None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("diccionario", type=Path)
    parser.add_argument("modo", choices=("radio", "knn"))
    parser.add_argument("valor", type=int)
    metodos = parser.add_mutually_exclusive_group()
    metodos.add_argument("--fqt", type=int, metavar="CAPACIDAD", help="Cadenas distintas por hoja del FQT")
    metodos.add_argument("--fhfqt", type=int, metavar="ALTURA", help="Niveles de pivotes del FHFQT")
    metodos.add_argument("--bkt", action="store_true", help="Construir un árbol BK por lote")
    args = parser.parse_args()
    try:
        if sys.stdin.isatty():
            consultas = [input("Palabra: ")]
        else:
            consultas = [
                linea.removesuffix(b"\r\n").removesuffix(b"\n").decode("utf-8")
                for linea in sys.stdin.buffer
            ]
        resultados = buscar(args.motor, args.diccionario, args.modo, args.valor,
                            consultas, bkt=args.bkt, fqt=args.fqt, fhfqt=args.fhfqt)
    except (ValueError, EOFError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    for i, respuesta in enumerate(resultados, 1):
        print(f"Consulta {i} · {respuesta.evaluaciones} distancias · {respuesta.tiempo_ns} ns")
        if respuesta.bkt is not None:
            indice = respuesta.bkt
            print(f"  BKT · {indice.nodos} nodos · {indice.ramas_podadas} ramas podadas")
        if respuesta.fqt is not None:
            fijo = respuesta.fqt
            nombre = "FQT" if args.fhfqt is None else f"FHFQT · Altura {fijo.niveles}"
            print(f"  {nombre} · Pivotes evaluados {fijo.evaluaciones_pivote} · "
                  f"Reutilizaciones entre nodos {fijo.usos_cache_nivel} · "
                  f"Distancias en hojas {fijo.evaluaciones_hoja} · "
                  f"Candidatos en hojas {fijo.candidatos_hoja}")
        if not respuesta.vecinos:
            print("  Sin coincidencias")
        for j, vecino in enumerate(respuesta.vecinos, 1):
            print(f"  {j}. {vecino.palabra!r}  d={vecino.distancia}  id={vecino.id}")


if __name__ == "__main__":
    main()
