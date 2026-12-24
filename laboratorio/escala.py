"""Compara los métodos exactos a escala por bloques verificables y reanudables."""

import argparse
import hashlib
import json
import platform
import random
import sqlite3
import subprocess
import sys
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
from itertools import groupby, product
from pathlib import Path
from tempfile import TemporaryDirectory

from laboratorio.buscar import buscar
from laboratorio.corpus import NORMALIZADOS, externo, huella, verificar

# El barrido completo va primero porque los demás se comprueban contra él.
METODOS = {
    "barrido": {}, "filtrado": {"filtrado": True}, "bkt": {"bkt": True},
    "fqa16": {"fqa": 16}, "fqa24": {"fqa": 24},
}


@dataclass(frozen=True)
class Plan:
    tamanos: tuple = (10_000, 25_000, 50_000, 100_000, 250_000, 500_000, 1_000_000)
    idiomas: tuple = ("es", "en")
    semillas: tuple = (1729, 1730, 1731, 1732, 1733)
    modos: tuple = (("radio", 0), ("radio", 1), ("radio", 2), ("radio", 3),
                    ("knn", 1), ("knn", 5), ("knn", 10), ("knn", 20))
    consultas: int = 1000
    bloque: int = 100
    repeticiones: int = 3
    calentamiento: int = 8
    reserva: int = 16

    def tareas(self):
        for n, semilla, idioma, (modo, valor), inicio in product(
            self.tamanos, self.semillas, self.idiomas, self.modos,
            range(0, self.consultas, self.bloque)
        ):
            yield n, semilla, idioma, modo, valor, inicio


PLANES = {
    "completo": Plan(),
    "piloto": Plan(semillas=(1729,), modos=(("radio", 1), ("knn", 5)),
                   consultas=16, bloque=16, reserva=0),
}


def consultas(palabras, plan):
    """Mismo lote para cada prefijo. Ninguna omisión existe en el mayor."""
    rng = random.Random(314159)
    universo = set(palabras)
    indices = list(range(min(plan.tamanos)))
    rng.shuffle(indices)
    lote = []
    inicio = plan.calentamiento + plan.reserva
    for i in indices:
        original = palabras[i]
        if not 6 <= len(original) <= 12:
            continue
        if len(lote) % 2:
            j = rng.randrange(1, len(original) - 1)
            consulta = original[:j] + original[j+1:]
            if consulta in universo or consulta in lote:
                continue
        else:
            consulta = original
        lote.append(consulta)
        if len(lote) == inicio + plan.consultas:
            return lote[:plan.calentamiento], lote[inicio:]
    raise ValueError("No hay suficientes consultas distintas en el prefijo menor")


def preparar(datos, plan):
    corpus = {}
    for idioma in plan.idiomas:
        ruta = datos / f"{idioma}.txt"
        verificar(ruta, *NORMALIZADOS[idioma])
        palabras = ruta.read_text(encoding="utf-8").splitlines()[:max(plan.tamanos)]
        if len(palabras) != max(plan.tamanos):
            raise ValueError("Corpus insuficiente para el plan")
        corpus[idioma] = palabras, *consultas(palabras, plan)
    return corpus


def identidad(motor, plan):
    return json.dumps(dict(
        version=2, plan=asdict(plan), metodos=METODOS, motor=huella(motor), corpus=NORMALIZADOS,
        sistema=[platform.system(), platform.release(), platform.machine()],
        python=platform.python_version(), codigo={
            nombre: huella(Path(__file__).with_name(nombre))
            for nombre in ("escala.py", "buscar.py", "corpus.py")
        },
    ), sort_keys=True)


@contextmanager
def transaccion(db):
    # Un solo escritor. Si se interrumpe una medición, SQLite descarta el bloque.
    with db:
        db.execute("BEGIN IMMEDIATE")
        yield


def abrir(db, firma):
    db.execute("PRAGMA synchronous=FULL")
    with transaccion(db):
        db.execute("CREATE TABLE IF NOT EXISTS protocolo (id INTEGER PRIMARY KEY CHECK(id=1), firma TEXT NOT NULL)")
        db.execute("""CREATE TABLE IF NOT EXISTS bloques (
            clave TEXT PRIMARY KEY, datos TEXT NOT NULL, sha256 TEXT NOT NULL)""")
        fila = db.execute("SELECT firma FROM protocolo WHERE id=1").fetchone()
        if fila is None and not db.execute("SELECT 1 FROM bloques LIMIT 1").fetchone():
            db.execute("INSERT INTO protocolo VALUES (1, ?)", (firma,))
        elif fila != (firma,):
            raise ValueError("Protocolo, motor o entorno diferente. Usa otra base de resultados.")


def sello(clave, datos):
    return hashlib.sha256((clave + "\n" + datos).encode()).hexdigest()


def leer(db, plan):
    validas = {json.dumps(t): t for t in plan.tareas()}
    guardados = {}
    for clave, datos, sha in db.execute("SELECT clave, datos, sha256 FROM bloques"):
        if clave not in validas or sha != sello(clave, datos):
            raise ValueError("Bloque desconocido o deteriorado. Revisa la copia de respaldo.")
        guardados[validas[clave]] = json.loads(datos)
    return guardados


def medir(motor, ruta, tarea, entradas, plan, turno):
    n, _, _, modo, valor, inicio = tarea
    calentamiento, lote = entradas
    queries = calentamiento + lote[inicio:inicio + plan.bloque] * plan.repeticiones
    # Cada método ocupa todas las posiciones a lo largo de los bloques.
    nombres = list(METODOS)
    orden = nombres[turno % len(nombres):] + nombres[:turno % len(nombres)]
    salidas = {m: buscar(motor, ruta, modo, valor, queries, **METODOS[m]) for m in orden}
    filas = []
    for i, respuestas in enumerate(zip(*(salidas[m] for m in nombres), strict=True)):
        ref = respuestas[0]
        if ref.evaluaciones != n:
            raise ValueError("El barrido no recorrió el tamaño esperado")
        for m, r in zip(nombres, respuestas):
            tope = n + (r.fqa.niveles if r.fqa else 0)
            if ref.vecinos != r.vecinos or not 0 <= r.evaluaciones <= tope or (r.bkt and r.bkt.nodos != n):
                raise ValueError(f"{m} difiere del barrido o del tamaño esperado")
        # Una omisión a radio cero debe producir una respuesta vacía.
        minima = None if modo == "radio" and valor == 0 and i % 2 else i % 2
        if (ref.vecinos[0].distancia if ref.vecinos else None) != minima:
            raise ValueError("Distancia de control inesperada")
        if modo == "knn" and len(ref.vecinos) != valor:
            raise ValueError("Cantidad de vecinos incorrecta")
        if i >= len(calentamiento):
            filas.append([x for r in respuestas for x in (r.tiempo_ns, r.evaluaciones)])
    if len(filas) != plan.bloque * plan.repeticiones:
        raise ValueError("Bloque incompleto")
    # Máximo acumulado de los hijos del proceso, separado de la memoria del índice.
    rss = None
    if sys.platform in ("darwin", "linux"):
        import resource
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        if sys.platform == "linux":
            rss *= 1024
    indices = {m: s[0].bkt or s[0].fqa for m, s in salidas.items()}
    return dict(medidas=filas, rss_max_bytes=rss, orden=orden, indices={
        m: [x.construccion_ns, x.distancias_construccion, x.bytes_indice]
        for m, x in indices.items() if x})


def ejecutar(db, motor, datos, plan, limite=None):
    existentes = leer(db, plan)
    tareas = list(plan.tareas())
    pendientes = [(i, t) for i, t in enumerate(tareas) if t not in existentes][:limite]
    if not pendientes:
        return
    corpus = preparar(datos, plan)
    with TemporaryDirectory(dir=datos) as temporal:
        ruta = Path(temporal) / "muestra.txt"
        for (n, semilla, idioma), grupo in groupby(pendientes, key=lambda par: par[1][:3]):
            palabras, calentamiento, lote = corpus[idioma]
            muestra = palabras[:n]
            random.Random(semilla).shuffle(muestra)
            ruta.write_text("\n".join(muestra) + "\n", encoding="utf-8", newline="\n")
            for i, tarea in grupo:
                clave = json.dumps(tarea)
                with transaccion(db):
                    if db.execute("SELECT 1 FROM bloques WHERE clave=?", (clave,)).fetchone():
                        continue
                    print(f"Inicio {i+1}/{len(tareas)} ·", *tarea, flush=True)
                    valores = medir(motor, ruta, tarea, (calentamiento, lote), plan, i)
                    texto = json.dumps(valores, separators=(",", ":"))
                    db.execute("INSERT INTO bloques VALUES (?, ?, ?)", (clave, texto, sello(clave, texto)))
                print(f"Confirmado {i+1}/{len(tareas)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motor", type=Path)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("base", type=Path)
    parser.add_argument("--perfil", choices=PLANES, default="completo")
    opciones = parser.add_mutually_exclusive_group()
    opciones.add_argument("--limite", type=int, help="Máximo de bloques nuevos en esta ejecución")
    opciones.add_argument("--estado", action="store_true", help="Consultar sin medir")
    parser.add_argument("--informe", type=Path, help="Directorio de salida para agregados")
    args = parser.parse_args()
    if args.limite is not None and args.limite <= 0:
        parser.error("Se requiere un límite positivo")
    plan = PLANES[args.perfil]
    try:
        datos, base = externo(args.corpus), externo(args.base)
        firma = identidad(args.motor, plan)
        if not args.estado:
            base.parent.mkdir(parents=True, exist_ok=True)
        uri = base.as_uri() + ("?mode=ro" if args.estado else "?mode=rwc")
        with closing(sqlite3.connect(uri, uri=True, timeout=0)) as db:
            if args.estado:
                if db.execute("SELECT firma FROM protocolo WHERE id=1").fetchone() != (firma,):
                    raise ValueError("El protocolo o entorno de esta base no coincide")
            else:
                abrir(db, firma)
                ejecutar(db, args.motor, datos, plan, args.limite)
            registros = leer(db, plan)
            print(f"Bloques confirmados {len(registros)}/{len(list(plan.tareas()))}")
            if args.informe:
                from laboratorio.informe_escala import generar
                generar(args.informe, args.perfil, plan, registros)
    except KeyboardInterrupt:
        sys.exit("Interrupción. Repite el comando para continuar desde los bloques confirmados.")
    except (ValueError, OSError, sqlite3.Error, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
