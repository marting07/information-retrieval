"""Reúne las tablas publicadas en `docs` para el explorador, sin repetir mediciones."""

import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
REPOSITORIO = "https://github.com/marting07/information-retrieval"
MEDIDAS = ("mediana", "p95", "media", "distancias", "construir", "mib", "recall", "cerca", "paga")
SERVIDOR = "Servidor compartido"
MAC = "Apple M2 Pro, 16 GiB, conectado a la corriente"
PALABRAS = dict(grupo="Palabras", filtros=["Idioma", "Palabras", "Consulta"], eje="n", medidas={},
                datos="FrequencyWords de Hermit Dave, OpenSubtitles 2018, CC BY-SA 4.0")
DOCUMENTOS = dict(grupo="Documentos", equipo=MAC, codigo="1cb0ae2181ee0b762edf074cf69c406dcde30ec6")
SQUAD = "SQuAD 1.1, CC BY-SA 4.0"
MESSIRVE = "MessIRve, CC BY-NC 4.0"
SEGUNDOS = dict(construir=["Construcción", "s"])
EXACTO = "Índice invertido, exacto"

# Cada medición conserva sus condiciones. Los tiempos solo se comparan dentro de una misma medición.
MEDICIONES = [
    dict(PALABRAS, id="fqt", nombre="FQT y rivales, un millón", archivos={"docs/fase3b3/fqt-1m.md": 1_000_000},
         guia="docs/fase3b3/fqt.md", equipo=MAC, codigo="6e9490cae95ed664d1c10b0996ba37f3ccf95157",
         muestra="100 consultas por idioma y 3 semillas de orden",
         nota="Es una sola corrida. Las diferencias de pocos puntos no son concluyentes."),
    dict(PALABRAS, id="matriz", nombre="Matriz de siete tamaños", archivos={"docs/fase3b3/resultados.md": None},
         guia="docs/fase3b3/README.md", equipo=MAC, codigo="147cb77b4b7c6bb2172c5fb7bc43854893a2280d",
         muestra="1 000 consultas por idioma, 5 semillas de orden y 3 repeticiones",
         nota="Es anterior a la distancia con límite. El motor actual es más rápido, sobre todo en el barrido filtrado."),
    dict(PALABRAS, id="costo", nombre="Construcción y búsqueda", archivos={"docs/fase3b6/resultados.md": None},
         guia="docs/fase3b6/README.md", equipo=MAC, codigo="cadd1fa5e46fc1e4d361eaf41d07ece5f37b7510",
         muestra="100 consultas por idioma y 3 semillas de orden. Los permutantes usan una",
         nota="Es una sola corrida, con tareas de fondo de macOS al final. Los puntos de equilibrio son órdenes de magnitud."),
    dict(PALABRAS, id="permutantes", nombre="Permutantes",
         archivos={"docs/fase3b3/permutantes-100k.md": 100_000, "docs/fase3b3/permutantes-1m.md": 1_000_000},
         guia="docs/fase3b3/permutantes.md", equipo=SERVIDOR, codigo=None,
         muestra="100 consultas por idioma y una semilla de orden",
         nota="Es anterior a la selección por histograma. El índice completo aparece más lento de lo que es ahora."),
    dict(PALABRAS, id="altura", nombre="Altura fija, palabras sintéticas", archivos={"docs/fase2c/informe.md": None},
         filtros=["Serie", "Palabras", "Consulta"], guia="docs/fase2c/README.md", equipo="Apple M2 Pro, 16 GiB",
         codigo="93ff340be371f289ef83ecfe99d52a187d13a463", muestra="24 consultas por serie y 5 repeticiones",
         medidas=dict(distancias=["Distancias calculadas", "por consulta"], mib=["Memoria del índice", "KiB"]),
         datos="Palabras de ocho letras generadas con semilla 1729",
         nota="Son palabras artificiales y pocas. Es anterior a la distancia con límite y a la memoria contigua del FQT."),
    dict(DOCUMENTOS, id="terminos", nombre="Buscar por términos", archivos={"docs/fase4a/resultados.md": None},
         filtros=["Colección", "Documentos", "Consulta"], eje="n", medidas={}, inicial="ndcg",
         guia="docs/fase4a/README.md",
         muestra="De 300 a 10 570 consultas, según la colección, y mediana de 3 rondas",
         datos=f"SciFact, CC BY 4.0 y ODC-By 1.0. {SQUAD}. XQuAD, CC BY-SA 4.0. {MESSIRVE}",
         nota="Ambos modelos usan el mismo índice invertido. Cambia el puntaje con que se ordenan los documentos."),
    dict(DOCUMENTOS, id="grafos", nombre="Documentos parecidos con k-NN y HSP", archivos={"docs/fase7/resultados.md": None},
         filtros=["Colección", "Documentos", "Visitas por consulta"], eje="consulta", medidas=SEGUNDOS,
         guia="docs/fase7/README.md", inicial="recall", muestra="300 párrafos apartados por colección y mediana de 3 rondas",
         datos=f"{SQUAD}. {MESSIRVE}",
         nota="Conviene comparar el recall con las mismas visitas, porque los tiempos varían hasta 38 % entre rondas. La construcción "
              "suma buscar los vecinos, con 12 hilos, y elegir los enlaces."),
    dict(DOCUMENTOS, id="nsw", nombre="Documentos parecidos con NSW", archivos={"docs/fase7/resultados-nsw.md": None},
         filtros=["Colección", "Documentos", "Visitas por consulta"], eje="consulta", medidas=SEGUNDOS,
         guia="docs/fase7/nsw.md", inicial="recall", muestra="300 párrafos apartados por colección y mediana de 3 rondas",
         datos=f"{SQUAD}. {MESSIRVE}",
         nota="Conviene comparar con k-NN y HSP el recall con las mismas visitas, porque los tiempos se midieron aparte. "
              "La construcción usa 1 hilo."),
    dict(DOCUMENTOS, id="kdtree", nombre="Documentos parecidos con kd-tree", archivos={"docs/fase5/resultados.md": None},
         filtros=["Colección", "Documentos", "Coordenadas"], eje="consulta",
         medidas=dict(recall=["Vecinos conservados", "%"], distancias=["Distancias frente al barrido", "%"]),
         guia="docs/fase5/README.md", muestra="300 consultas por colección y mediana de 3 rondas", datos=f"{SQUAD}. {MESSIRVE}",
         nota="El kd-tree y el barrido dan la misma respuesta sobre vectores reducidos. Lo que se pierde es por reducir los "
              "documentos a pocas coordenadas."),
    dict(DOCUMENTOS, id="copias", nombre="Copias con MinHash y LSH", archivos={"docs/fase6/resultados.md": None},
         filtros=["Colección", "Documentos", "Palabras por secuencia"], eje="n",
         medidas=dict(SEGUNDOS, recall=["Parejas con Jaccard ≥ 0.3", "%"]), guia="docs/fase6/README.md",
         muestra="Todas las parejas de la colección y mediana de 3 rondas", datos=MESSIRVE,
         nota="El tiempo es de toda la colección, no de una consulta. En los dos tamaños menores, el porcentaje se calcula con "
              "las parejas publicadas.")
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
    tipo = familia(metodo)
    return {**base, "metodo": metodo, "familia": tipo, "aprox": tipo == "Permutantes", **dict.fromkeys(MEDIDAS), **medidas}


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


def valor(texto):
    """Número de una celda. Omite el signo de porcentaje y la predicción entre paréntesis."""
    return float(texto.split("%")[0].split("(")[0])


def documento(n, coleccion, caso, metodo, tipo, aprox=False, **medidas):
    return dict(n=int(n), idioma=coleccion, consulta=caso, metodo=metodo, familia=tipo, aprox=aprox, **medidas)


def leer_altura(texto):
    construccion, consultas = tablas(texto)
    indices = {(r["N"], r["Método"]): dict(construir=valor(r["ms"]), mib=valor(r["KiB"])) for r in construccion}
    return [documento(r["N"], r["Serie"], "5 vecinos" if r["Consulta"] == "5-NN" else r["Consulta"].lower(),
                      r["Método"], r["Método"].split()[0], mediana=valor(r["p50"]), p95=valor(r["p95"]),
                      distancias=valor(r["Distancias"]), **indices.get((r["N"], r["Método"]), {})) for r in consultas]


def leer_terminos(texto):
    indices, calidad = tablas(texto)
    indices = {r["Colección"]: r for r in indices}
    filas = []
    for r in calidad:
        indice, modelo = indices[r["Colección"]], {"tfidf": "TF-IDF", "bm25": "BM25"}[r["Modelo"]]
        filas.append(documento(indice["Documentos"], r["Colección"], "todas", modelo, modelo, mediana=valor(r["p50 ms"]),
                               p95=valor(r["p95 ms"]), ndcg=valor(r["nDCG@10"]), mrr=valor(r["MRR@10"]),
                               recall10=valor(r["Recall@10"]), recall100=valor(r["Recall@100"]),
                               construir=valor(indice["Construcción ms"]), mib=valor(indice["MiB"])))
    return filas


def leer_grafos(texto):
    tamanos, construccion, busqueda = tablas(texto)
    tamanos = {r["Colección"]: r["Documentos indexados"] for r in tamanos}
    grafos = {(r["Colección"], r["Grafo"]): dict(
        construir=round(valor(r["Buscar vecinos s"]) + valor(r["Elegir enlaces s"]), 2), mib=valor(r["MiB"]),
        enlaces=valor(r["Enlaces por documento"])) for r in construccion}
    visitas = sorted({int(r["Documentos visitados"]) for r in busqueda if r["Grafo"] != "exacto"})
    filas = []
    for r in busqueda:
        coleccion, grafo = r["Colección"], r["Grafo"]
        medidas = dict(mediana=valor(r["p50 ms"]), recall=valor(r["Recall@10"]))
        if grafo == "exacto":
            # No depende de las visitas. Se repite para compararla en cada caso.
            filas += [documento(tamanos[coleccion], coleccion, f"{v} visitas", EXACTO, "Exacto", **medidas) for v in visitas]
            continue
        nombre = "HSP" if grafo == "hsp" else grafo.removeprefix("knn-") + "-NN"
        filas.append(documento(tamanos[coleccion], coleccion, f"{r['Documentos visitados']} visitas", nombre,
                               "HSP" if grafo == "hsp" else "k-NN", True, **medidas, **grafos[coleccion, grafo]))
    return filas


def leer_nsw(texto):
    exactas, grafos = tablas(texto)
    visitas = [c for c in grafos[0] if c.isdigit()]
    filas = [documento(r["Documentos indexados"], r["Colección"], f"{v} visitas", EXACTO, "Exacto",
                       mediana=valor(r["Búsqueda exacta p50 ms"]), recall=100.0) for r in exactas for v in visitas]
    tamanos = {r["Colección"]: r["Documentos indexados"] for r in exactas}
    for r in grafos:
        nombre = f"NSW {r['Enlaces al insertar']}, inserta con {r['Visitas al insertar']} visitas"
        nombre += {"orden": "", "azar": ", al azar"}[r["Orden"]]
        for v in visitas:
            recall, mediana = r[v].split(" · ")
            filas.append(documento(tamanos[r["Colección"]], r["Colección"], f"{v} visitas", nombre, "NSW", True,
                                   mediana=valor(mediana), recall=valor(recall), construir=valor(r["Construcción s"]),
                                   mib=valor(r["MiB"]), enlaces=valor(r["Enlaces por documento"])))
    return filas


def leer_kdtree(texto):
    exactas, reducidas = tablas(texto)
    exactas = {r["Colección"]: r for r in exactas}
    casos = sorted({(r["Colección"], int(r["D"])) for r in reducidas})
    filas = [documento(exactas[c]["Documentos"], c, f"{d} coordenadas", EXACTO, "Exacto",
                       mediana=valor(exactas[c]["p50 ms"]), recall=100.0) for c, d in casos]
    for r in reducidas:
        comunes = dict(recall=valor(r["Vecinos conservados"]), vector=valor(r["Documentos con vector"]))
        arbol = dict(mediana=valor(r["kd-tree p50 ms"]), construir=valor(r["Construcción ms"]),
                     distancias=valor(r["Distancias del kd-tree frente al barrido"]))
        for tipo, medidas in [("Barrido", dict(mediana=valor(r["Barrido p50 ms"]), distancias=100.0)), ("kd-tree", arbol)]:
            filas.append(documento(exactas[r["Colección"]]["Documentos"], r["Colección"], f"{r['D']} coordenadas",
                                   f"{tipo}, {r['Proyección'].lower()}", tipo, True, **medidas, **comunes))
    return filas


def leer_copias(texto):
    recuperadas, crecimiento = tablas(texto)
    mayor = max(int(r["Documentos"]) for r in crecimiento)
    exactas = {(r["Documentos"], r["W"]): int(r["Parejas con Jaccard ≥ 0.3"]) for r in crecimiento if r["Método"] == "Exacto"}

    def copia(n, r, metodo, **calidad):
        exacto = metodo == "Exacto"
        return documento(n, "MessIRve, español", f"{r['W']} palabras", "Índice de secuencias, exacto" if exacto
                         else f"MinHash {metodo}", "Exacto" if exacto else "MinHash", not exacto, total=valor(r["Total s"]),
                         construir=valor(r["Construcción s"]), comparar=valor(r["Comparación s"]), mib=valor(r["MiB"]),
                         verificadas=int(r["Parejas verificadas"]), **calidad)

    filas = [copia(mayor, r, r["Bandas × filas"], recall=valor(r["Jaccard ≥ 0.3"]), jaccard5=valor(r["Jaccard ≥ 0.5"]),
                   jaccard7=valor(r["Jaccard ≥ 0.7"])) for r in recuperadas]
    # El tamaño mayor de esta tabla repite las filas anteriores.
    return filas + [copia(r["Documentos"], r, r["Método"], recall=round(
        100 * int(r["Parejas con Jaccard ≥ 0.3"]) / exactas[r["Documentos"], r["W"]], 1))
        for r in crecimiento if int(r["Documentos"]) < mayor]


LECTORES = dict(altura=leer_altura, terminos=leer_terminos, grafos=leer_grafos, nsw=leer_nsw, kdtree=leer_kdtree,
                copias=leer_copias)


def reunir(raiz=RAIZ):
    salida = []
    for m in MEDICIONES:
        filas = []
        for archivo, formas in m["archivos"].items():
            texto = (raiz / archivo).read_text(encoding="utf-8")
            filas += LECTORES[m["id"]](texto) if m["id"] in LECTORES else leer(texto, formas)
        filas.sort(key=lambda f: (f["idioma"] != "es", f["n"], f["consulta"], f["metodo"]))
        salida.append({**{k: v for k, v in m.items() if k != "archivos"}, "tablas": list(m["archivos"]), "filas": filas})
    return salida


def generar(destino, visor):
    """Escribe la vista de resultados con un enlace relativo al visor de recorridos."""
    plantilla = Path(__file__).with_name("resultados.html").read_text(encoding="utf-8")
    datos = json.dumps(dict(mediciones=reunir(), repositorio=REPOSITORIO), separators=[",", ":"])
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(plantilla.replace("__VISOR__", visor).replace("__RESULTADOS__", datos.replace("<", r"\u003c")),
                       encoding="utf-8")
