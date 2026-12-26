"""Cliente de búsqueda exacta y aproximada. La entrada contiene una consulta UTF-8 por línea."""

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


EXTRA_PERM = (
    "build_ns,build_evaluations,index_bytes,permutants,rank_comparisons,"
    "candidates,candidate_reuses"
).split(",")


EXTRA_INV = "build_ns,build_evaluations,index_bytes,references,visited,candidates".split(",")


EXTRA_FQA = "build_ns,build_evaluations,index_bytes,levels,candidates".split(",")


@dataclass(frozen=True)
class MedidasFQA:
    construccion_ns: int
    distancias_construccion: int
    bytes_indice: int
    niveles: int
    candidatos: int


@dataclass(frozen=True)
class MedidasPermutantes:
    construccion_ns: int
    distancias_construccion: int
    bytes_indice: int
    referencias: int
    comparaciones: int
    candidatos: int
    reusos: int


@dataclass(frozen=True)
class MedidasInvertido:
    construccion_ns: int
    distancias_construccion: int
    bytes_indice: int
    referencias: int
    recorridas: int
    candidatos: int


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
    permutantes: MedidasPermutantes | None = None
    fqa: MedidasFQA | None = None
    invertido: MedidasInvertido | None = None


def leer(texto: str, cantidad: int, *, bkt: bool = False, fqt: bool = False,
         permutantes: bool = False, fqa: bool = False, invertido: bool = False) -> list[Respuesta]:
    filas = csv.reader(io.StringIO(texto, newline=""), strict=True)
    if sum((bkt, fqt, permutantes, fqa, invertido)) > 1:
        raise ValueError("Elige un único índice")
    cabecera = CABECERA + (EXTRA_BKT if bkt else EXTRA_FQT if fqt else EXTRA_PERM if permutantes
                             else EXTRA_FQA if fqa else EXTRA_INV if invertido else [])
    if next(filas, None) != cabecera:
        raise ValueError("Cabecera de búsqueda inesperada")
    lotes: list[list[Vecino]] = []
    medidas = []
    for fila in filas:
        if len(fila) != len(cabecera):
            raise ValueError("Número de columnas inesperado")
        q, pos, objeto, palabra, distancia, tiempo, conteo, carga, *extra = fila
        indice = MedidasBKT(*map(int, extra)) if bkt else None
        fijo = MedidasFQT(*map(int, extra)) if fqt else None
        if fijo and (fijo.evaluaciones_pivote > fijo.niveles or
                     fijo.evaluaciones_pivote + fijo.evaluaciones_hoja != int(conteo)):
            raise ValueError("Conteo de distancias del FQT inconsistente")
        perm = MedidasPermutantes(*map(int, extra)) if permutantes else None
        if perm and not (
            0 <= perm.reusos <= min(perm.referencias, perm.candidatos)
            and max(perm.referencias, perm.candidatos) <= perm.comparaciones
            and perm.distancias_construccion == perm.referencias * perm.comparaciones
            and perm.referencias + perm.candidatos - perm.reusos == int(conteo) <= perm.comparaciones
        ):
            raise ValueError("Conteo de permutantes inconsistente")
        arreglo = MedidasFQA(*map(int, extra)) if fqa else None
        if arreglo and arreglo.niveles + arreglo.candidatos != int(conteo):
            raise ValueError("Conteo de distancias del FQA inconsistente")
        listas = MedidasInvertido(*map(int, extra)) if invertido else None
        if listas and listas.referencias + listas.candidatos != int(conteo):
            raise ValueError("Conteo de distancias del índice invertido inconsistente")
        consulta, rango = int(q), int(pos)
        valores = int(tiempo), int(conteo), int(carga), indice, fijo, perm, arreglo, listas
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
           fhfqt: int | None = None, permutantes: tuple[int, int] | None = None,
           filtrado: bool = False, fqa: int | None = None,
           invertido: tuple[int, int, int] | None = None) -> list[Respuesta]:
    if modo not in ("radio", "knn") or valor < 0 or (modo == "knn" and valor == 0):
        raise ValueError("Se requiere radio ≥ 0 o k ≥ 1")
    if any("\n" in q or q.endswith("\r") for q in consultas):
        raise ValueError("Cada consulta debe ocupar una línea")
    entrada = "".join(q + "\n" for q in consultas).encode("utf-8")
    opciones = ["--bkt"] if bkt else ["--filtrado"] if filtrado else []
    if sum((filtrado, bkt, fqt is not None, fhfqt is not None, fqa is not None,
            permutantes is not None, invertido is not None)) > 1:
        raise ValueError("Elige un único índice")
    if permutantes is not None:
        p, b = permutantes
        if p <= 0 or b <= 0:
            raise ValueError("Se requieren cantidades positivas de permutantes y candidatos")
        opciones = ["--permutantes", str(p), str(b)]
    elif invertido is not None:
        if min(invertido) <= 0:
            raise ValueError("El índice invertido requiere tres enteros positivos")
        opciones = ["--invertido", *map(str, invertido)]
    elif fqa is not None:
        if fqa < 0:
            raise ValueError("El FQA requiere altura no negativa")
        opciones = ["--fqa", str(fqa)]
    elif fhfqt is not None:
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
    return leer(proceso.stdout.decode("utf-8"), len(consultas), bkt=bkt,
                fqt=fqt is not None or fhfqt is not None, permutantes=permutantes is not None,
                fqa=fqa is not None, invertido=invertido is not None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("diccionario", type=Path)
    parser.add_argument("modo", choices=("radio", "knn"))
    parser.add_argument("valor", type=int)
    metodos = parser.add_mutually_exclusive_group()
    metodos.add_argument("--fqt", type=int, metavar="CAPACIDAD", help="Cadenas distintas por hoja del FQT")
    metodos.add_argument("--fhfqt", type=int, metavar="ALTURA", help="Niveles de pivotes del FHFQT")
    metodos.add_argument("--fqa", type=int, metavar="ALTURA", help="Pivotes del arreglo de consultas fijas")
    metodos.add_argument("--permutantes", type=int, nargs=2, metavar=("P", "B"),
                         help="Búsqueda aproximada con P referencias y hasta B candidatos")
    metodos.add_argument("--invertido", type=int, nargs=3, metavar=("M", "K", "B"),
                         help="Búsqueda aproximada por las K referencias más cercanas de M y hasta B candidatos")
    metodos.add_argument("--filtrado", action="store_true",
                         help="Barrido que descarta por longitud antes de medir")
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
                            consultas, filtrado=args.filtrado, bkt=args.bkt, fqt=args.fqt, fhfqt=args.fhfqt, fqa=args.fqa,
                            permutantes=tuple(args.permutantes) if args.permutantes else None,
                            invertido=tuple(args.invertido) if args.invertido else None)
    except (ValueError, EOFError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    for i, respuesta in enumerate(resultados, 1):
        print(f"Consulta {i} · {respuesta.evaluaciones} distancias · {respuesta.tiempo_ns} ns")
        if respuesta.permutantes is not None:
            m = respuesta.permutantes
            print(f"  Permutantes · {m.referencias} referencias · {m.comparaciones} comparaciones · "
                  f"{m.candidatos} candidatos · Reusos {m.reusos}")
            if m.candidatos < m.comparaciones:
                print("  Búsqueda aproximada · Pueden faltar vecinos.")
        if respuesta.fqa is not None:
            print(f"  FQA · Altura {respuesta.fqa.niveles} · Candidatos {respuesta.fqa.candidatos}")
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
