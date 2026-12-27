"""Reúne las tablas publicadas en `docs` para el explorador, sin repetir mediciones."""

import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
REPOSITORIO = "https://github.com/marting07/information-retrieval"
MEDIDAS = ("mediana", "p95", "media", "distancias", "construir", "mib", "recall", "cerca", "paga")
SERVIDOR = "Servidor compartido"
MAC = "Apple M2 Pro, 16 GiB, conectado a la corriente"

# Cada medición conserva sus condiciones. Los tiempos solo se comparan dentro de una misma medición.
MEDICIONES = [
    dict(id="fqt", nombre="FQT y rivales, un millón", archivos={"docs/fase3b3/fqt-1m.md": 1_000_000},
         guia="docs/fase3b3/fqt.md", equipo=MAC, codigo="6e9490cae95ed664d1c10b0996ba37f3ccf95157",
         muestra="100 consultas por idioma y 3 semillas de orden",
         nota="Es una sola corrida. Las diferencias de pocos puntos no son concluyentes."),
    dict(id="matriz", nombre="Matriz de siete tamaños", archivos={"docs/fase3b3/resultados.md": None},
         guia="docs/fase3b3/README.md", equipo=MAC, codigo="147cb77b4b7c6bb2172c5fb7bc43854893a2280d",
         muestra="1 000 consultas por idioma, 5 semillas de orden y 3 repeticiones",
         nota="Es anterior a la distancia con límite. El motor actual es más rápido, sobre todo en el barrido filtrado."),
    dict(id="costo", nombre="Construcción y búsqueda", archivos={"docs/fase3b6/resultados.md": None},
         guia="docs/fase3b6/README.md", equipo=SERVIDOR, codigo="e7f115205690d9faa8bb3761330a8e415faf99b8",
         muestra="100 consultas por idioma y 3 semillas de orden. El invertido usa una",
         nota="Los tiempos varían entre corridas. Los puntos de equilibrio son órdenes de magnitud."),
    dict(id="permutantes", nombre="Permutantes",
         archivos={"docs/fase3b3/permutantes-100k.md": 100_000, "docs/fase3b3/permutantes-1m.md": 1_000_000},
         guia="docs/fase3b3/permutantes.md", equipo=SERVIDOR, codigo=None,
         muestra="100 consultas por idioma y una semilla de orden",
         nota="Es anterior a la selección por histograma. El índice completo aparece más lento de lo que es ahora."),
]

COLUMNAS = {"Mediana ms": "mediana", "p95 ms": "p95", "Media ms": "media", "Distancias %": "distancias",
            "Construir ms": "construir", "Construir s": "construir", "MiB": "mib", "Recall": "recall",
            "Recall %": "recall", "Igual de cerca": "cerca", "Se paga en": "paga"}
CLAVES = {"N", "Idioma", "Consulta", "Método"}
CELDA = re.compile(r"\**([\d.]+)\** / ([\d.]+) · ([\d.]+) %")


def tablas(texto):
    """Tablas Markdown como listas de diccionarios, una por encabezado."""
    salida, actual = [], None
    for linea in texto.splitlines():
        if not linea.startswith("|"):
            actual = None
            continue
        celdas = [c.strip() for c in linea.strip("|").split("|")]
        if actual is None:
            actual = celdas, []
            salida.append(actual[1])
        elif not set(linea) <= set("|-: "):
            actual[1].append(dict(zip(actual[0], celdas, strict=True)))
    return salida


def numero(texto):
    return None if texto == "–" else float(texto)


def consulta(texto):
    modo, valor = texto.split()
    if modo != "knn":
        return texto
    return f"{valor} vecino" if valor == "1" else f"{valor} vecinos"


def familia(metodo):
    return "Permutantes" if metodo.startswith(("Completo", "Invertido")) else metodo.split()[0]


def fila(base, metodo, medidas):
    return {**base, "metodo": metodo, "familia": familia(metodo), **dict.fromkeys(MEDIDAS), **medidas}


def leer(texto, formas=None):
    """Filas de un informe. `formas` da el tamaño cuando la tabla no lo incluye."""
    filas = []
    for tabla in tablas(texto):
        for r in tabla:
            if not {"Idioma", "Consulta"} <= set(r) or "Menor costo total" in r:
                continue
            base = dict(n=int(r["N"]) if "N" in r else formas, idioma=r["Idioma"], consulta=consulta(r["Consulta"]))
            if "Método" in r:
                medidas = {}
                for columna in set(r) - CLAVES:
                    valor = numero(r[columna])
                    medidas[COLUMNAS[columna]] = valor * 1000 if columna == "Construir s" and valor else valor
                filas.append(fila(base, r["Método"], medidas))
                continue
            for metodo in set(r) - CLAVES - {"Semillas"}:
                mediana, p95, distancias = map(float, CELDA.fullmatch(r[metodo]).groups())
                filas.append(fila(base, metodo.replace("Barrido filtrado", "Filtrado"),
                                  dict(mediana=mediana, p95=p95, distancias=distancias)))
    return filas


def reunir(raiz=RAIZ):
    salida = []
    for m in MEDICIONES:
        filas = [f for archivo, formas in m["archivos"].items()
                 for f in leer((raiz / archivo).read_text(encoding="utf-8"), formas)]
        filas.sort(key=lambda f: (f["idioma"] != "es", f["n"], f["consulta"], f["metodo"]))
        salida.append({**{k: v for k, v in m.items() if k != "archivos"}, "tablas": list(m["archivos"]), "filas": filas})
    return salida


def generar(destino, visor):
    """Escribe la vista de resultados con un enlace relativo al visor de recorridos."""
    plantilla = Path(__file__).with_name("resultados.html").read_text(encoding="utf-8")
    datos = json.dumps(dict(mediciones=reunir(), repositorio=REPOSITORIO), separators=(",", ":"))
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(plantilla.replace("__VISOR__", visor).replace("__RESULTADOS__", datos.replace("<", r"\u003c")),
                       encoding="utf-8")
