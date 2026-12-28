import io
import json
import subprocess
import tarfile
import unittest
from math import log
from pathlib import Path
from random import Random
from statistics import fmean, pvariance
from tempfile import TemporaryDirectory

from laboratorio import (
    amortizar, copias, distancias, documentos, fqt_escala, grafos, minhash, nsw, parecidos, permutantes_escala, resultados, vectores,
)
from laboratorio.buscar import Vecino, buscar
from laboratorio.demo import Resultado, ejecutar

MOTOR = Path(__file__).resolve().parents[1] / "target/debug/proximidad"


class Integracion(unittest.TestCase):
    def test_lote_equivale_a_consultas_individuales(self):
        ids = ["uno", "niñez"]
        lote = ejecutar(MOTOR, ids)
        self.assertEqual(lote, [r for q in ids for r in ejecutar(MOTOR, [q])])
        self.assertEqual(lote, [
            Resultado(q, rango, item, distancia, 0, 0)
            for q in ids
            for rango, item, distancia in [(1, "doc-a", 0), (2, "doc-b", 1)]
        ])

    def test_falla_sin_identificador(self):
        for ids in ([], ["  "], ["uno", ""]):
            with self.subTest(ids=ids), self.assertRaises(subprocess.CalledProcessError) as error:
                ejecutar(MOTOR, ids)
            self.assertEqual(error.exception.returncode, 2)
            self.assertEqual(error.exception.stdout, b"")

    def test_identificadores_con_delimitadores_csv(self):
        for consulta in ['a,b', 'a"b', 'a\nb', 'a\rb']:
            with self.subTest(consulta=consulta):
                filas = ejecutar(MOTOR, [consulta])
                self.assertEqual([r.query_id for r in filas], [consulta, consulta])


class Busqueda(unittest.TestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory
        from laboratorio.buscar import buscar

        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.path = Path(temporal.name) / "palabras.txt"
        self.path.write_text("casa\ncasas\ncosa\nperro\n", encoding="utf-8")
        self.buscar = lambda modo, n, qs: buscar(MOTOR, self.path, modo, n, qs)

    def test_piloto_excluye_calentamiento_y_comprueba_ambos_modos(self):
        from laboratorio.experimento_corpus import comparar, REPETICIONES

        for modo, valor in (("knn", 2), ("radio", 1)):
            ref, arbol = comparar(MOTOR, self.path, ["casa", "csa"], modo, valor, modo == "knn", n=4)
            self.assertEqual(len(ref), 2 * REPETICIONES)
            self.assertEqual([r.vecinos for r in ref], [r.vecinos for r in arbol])
            with self.assertRaises(ValueError):
                comparar(MOTOR, self.path, ["casa", "cosa"], modo, valor, False, n=4)

    def test_escala_radio_cero_y_vecinos(self):
        from laboratorio.escala import METODOS, Plan, medir

        # El FQA 24 necesita al menos 24 formas distintas.
        with self.path.open("a", encoding="utf-8") as f:
            f.writelines(f"relleno{chr(97 + i)}\n" for i in range(26))
        plan = Plan(bloque=2)
        for modo, valor in (("radio", 0), ("radio", 2), ("knn", 3)):
            tarea = (30, 17, "es", modo, valor, 0)
            entradas = (["cosa", "osa"], ["casa", "csa"])
            for turno, primero in enumerate(METODOS):
                dato = medir(MOTOR, self.path, tarea, entradas, plan, turno)
                self.assertEqual(dato["orden"][0], primero)
                self.assertEqual(set(dato["indices"]), {"bkt", "fqa16", "fqa24"})
                self.assertEqual([len(f) for f in dato["medidas"]], [2 * len(METODOS)] * 6)
                self.assertNotIn("casa", str(dato))
                with self.assertRaises(ValueError):
                    medir(MOTOR, self.path, tarea, ([], ["casa", "cosa"]), plan, turno)

    def test_radio_y_vecinos_con_empate(self):
        from laboratorio.buscar import Vecino, buscar

        esperados = (Vecino(1, "casa", 0), Vecino(2, "casas", 1), Vecino(3, "cosa", 1))
        resultados = self.buscar("radio", 1, ["casa", "", "casa"])
        self.assertEqual([r.vecinos for r in resultados], [esperados, (), esperados])
        self.assertTrue(all(r.evaluaciones == 4 for r in resultados))
        self.assertEqual(self.buscar("knn", 2, ["casa"])[0].vecinos, esperados[:2])
        self.assertEqual(len(self.buscar("knn", 99, ["casa"])[0].vecinos), 4)
        self.assertEqual(self.buscar("radio", 0, []), [])

    def test_unicode_duplicados_y_csv(self):
        palabras = ["", "niño", "niño", 'a,"b"', " casa ", "🦀", "Á", "A\u0301"]
        self.path.write_bytes(("\r\n".join(palabras) + "\r\n").encode())
        lote = self.buscar("radio", 0, palabras)
        self.assertEqual([r.vecinos[0].palabra for r in lote], palabras)
        self.assertEqual([v.id for v in lote[1].vecinos], [2, 3])
        for q, r in zip(palabras, lote, strict=True):
            self.assertEqual(self.buscar("radio", 0, [q])[0].vecinos, r.vecinos)

    def test_diccionario_vacio(self):
        self.path.write_bytes(b"")
        for modo, n in [("radio", 0), ("knn", 1)]:
            respuesta, = self.buscar(modo, n, ["x"])
            self.assertEqual((respuesta.vecinos, respuesta.evaluaciones), ((), 0))

    def test_argumentos_y_utf8_invalidos(self):
        for modo, n in [("radio", "-1"), ("knn", "0"), ("knn", "dos")]:
            p = subprocess.run([MOTOR, modo, n, self.path], input=b"x\n", capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
        self.path.write_bytes(b"\xff")
        with self.assertRaises(subprocess.CalledProcessError):
            self.buscar("radio", 1, ["x"])


class BarridoFiltrado(unittest.TestCase):
    def test_mismos_vecinos_con_menos_distancias(self):
        from laboratorio.buscar import buscar

        ruta = MOTOR.parents[2] / "ejemplos/palabras.txt"
        consultas = ["casa", "perro", "", "casa"]
        for modo, valor in [("radio", 0), ("radio", 1), ("knn", 2)]:
            referencia = buscar(MOTOR, ruta, modo, valor, consultas)
            lote = buscar(MOTOR, ruta, modo, valor, consultas, filtrado=True)
            self.assertEqual([r.vecinos for r in referencia], [r.vecinos for r in lote])
        # Con radio 0 solo miden cuatro letras casa y cosa.
        self.assertEqual(buscar(MOTOR, ruta, "radio", 0, ["casa"], filtrado=True)[0].evaluaciones, 2)
        with self.assertRaises(ValueError):
            buscar(MOTOR, ruta, "radio", 1, ["casa"], filtrado=True, bkt=True)


class ArregloFQA(unittest.TestCase):
    def test_lote_contadores_y_parametros(self):
        from laboratorio.buscar import buscar

        ruta = MOTOR.parents[2] / "ejemplos/fqt.txt"
        consultas = ["ab", "zzzz", "", "ab"]
        for modo, valor in [("radio", 0), ("radio", 1), ("knn", 2)]:
            referencia = buscar(MOTOR, ruta, modo, valor, consultas)
            for altura in (0, 2, 5):
                lote = buscar(MOTOR, ruta, modo, valor, consultas, fqa=altura)
                self.assertEqual([r.vecinos for r in referencia], [r.vecinos for r in lote])
                self.assertEqual({r.fqa.niveles for r in lote}, {altura})
                self.assertEqual(lote[0].fqa.distancias_construccion, 5 * altura)
        for altura in ("-1", "6", "dos"):
            p = subprocess.run([MOTOR, "--fqa", altura, "radio", "1", ruta], input=b"ab\n", capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
        for opciones in [dict(fqa=-1), dict(fqa=1, bkt=True), dict(fqa=1, fhfqt=1)]:
            with self.assertRaises(ValueError):
                buscar(MOTOR, ruta, "radio", 1, ["ab"], **opciones)


class ArbolBK(unittest.TestCase):
    def test_lote_y_medidas_de_indice(self):
        from laboratorio.buscar import buscar

        ruta = MOTOR.parents[2] / "ejemplos/palabras.txt"
        consultas = ["casa", "perro", "", "casa"]
        for modo, valor in [("radio", 1), ("knn", 2)]:
            referencia = buscar(MOTOR, ruta, modo, valor, consultas)
            lote = buscar(MOTOR, ruta, modo, valor, consultas, bkt=True)
            for a, b in zip(referencia, lote, strict=True):
                self.assertIsNone(a.bkt)
                self.assertEqual(a.vecinos, b.vecinos)
                self.assertEqual(b.bkt.nodos, 4)
                self.assertEqual(b.bkt.distancias_construccion, 4)
                self.assertGreater(b.bkt.bytes_indice, 0)
                self.assertEqual(b.bkt.construccion_ns, lote[0].bkt.construccion_ns)
            self.assertEqual(lote[0].evaluaciones, 3)
            self.assertEqual(lote[0].bkt.ramas_podadas, 1)

    def test_duplicados_escapes_y_consultas_sin_vecinos(self):
        from tempfile import TemporaryDirectory
        from laboratorio.buscar import buscar

        with TemporaryDirectory() as d:
            ruta = Path(d) / "diccionario.txt"
            for texto in ["", '\nñ\nñ\na,"b"\n']:
                ruta.write_text(texto, encoding="utf-8")
                qs = ["", "ñ", 'a,"b"', "ausente"]
                lote = buscar(MOTOR, ruta, "radio", 0, qs, bkt=True)
                for q, respuesta in zip(qs, lote, strict=True):
                    esperado, = buscar(MOTOR, ruta, "radio", 0, [q])
                    self.assertEqual(esperado.vecinos, respuesta.vecinos)
                    self.assertEqual(respuesta.bkt.nodos, 3 if texto else 0)
                self.assertFalse(lote[-1].vecinos)


class ArbolConsultasFijas(unittest.TestCase):
    def test_cache_por_consulta(self):
        from laboratorio.buscar import buscar

        ruta = MOTOR.parents[2] / "ejemplos/fqt.txt"
        qs = ["ab", "cc", "sin resultados", "ab"]
        for modo, valor in [("radio", 1), ("knn", 2)]:
            lote = buscar(MOTOR, ruta, modo, valor, qs, fqt=1)
            referencia = buscar(MOTOR, ruta, modo, valor, qs)
            for r, esperado in zip(lote, referencia, strict=True):
                self.assertEqual(r.vecinos, esperado.vecinos)
                self.assertIsNone(r.bkt)
                self.assertEqual(r.fqt.distancias_construccion, 9)
                self.assertEqual(r.fqt.niveles, 2)
                self.assertEqual(r.fqt.nodos, 8)
                self.assertEqual(r.fqt.construccion_ns, lote[0].fqt.construccion_ns)
            self.assertEqual(lote[0].fqt, lote[-1].fqt)
            self.assertEqual(lote[0].fqt.usos_cache_nivel, 1)

    def test_filas_especiales_y_diccionario_vacio(self):
        from laboratorio.buscar import buscar
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as d:
            ruta = Path(d) / "prueba.txt"
            qs = ["ñ", "", 'a,"b"', "ausente"]
            for texto in ["", '\nñ\nñ\na,"b"\n']:
                ruta.write_text(texto, encoding="utf-8")
                lote = buscar(MOTOR, ruta, "radio", 0, qs, fqt=1)
                for q, r in zip(qs, lote, strict=True):
                    esperado, = buscar(MOTOR, ruta, "radio", 0, [q])
                    self.assertEqual(r.vecinos, esperado.vecinos)
                self.assertFalse(lote[-1].vecinos)

    def test_rechaza_capacidad_invalida_e_indices_simultaneos(self):
        from laboratorio.buscar import buscar

        ruta = MOTOR.parents[2] / "ejemplos/fqt.txt"
        for flags in [("--fqt", "0"), ("--fqt", "-1"), ("--bkt", "--fqt", "1")]:
            p = subprocess.run([MOTOR, *flags, "knn", "2", ruta], input=b"ab\n", capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
        with self.assertRaises(ValueError):
            buscar(MOTOR, ruta, "knn", 2, ["ab"], bkt=True, fqt=1)


class Explorador(unittest.TestCase):
    def test_recorridos_portatiles(self):
        import json
        import sys
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "visor.html"
            subprocess.run(
                [sys.executable, "-B", "-m", "laboratorio.visualizar", "--salida", archivo],
                cwd=MOTOR.parents[2], check=True, capture_output=True,
            )
            contenido = archivo.read_text(encoding="utf-8")
            medidos = archivo.with_name("visor-resultados.html").read_text(encoding="utf-8")
        self.assertIn('href="visor-resultados.html"', contenido)
        self.assertIn('href="visor.html"', medidos)
        incluidos = json.loads(medidos.split('type="application/json">')[1].split("</script>")[0])
        self.assertEqual(incluidos["mediciones"], resultados.reunir())
        self.assertNotIn("__RECORRIDOS__", contenido)
        ejemplos = json.loads(contenido.split('type="application/json">')[1].split("</script>")[0])
        self.assertEqual(len(ejemplos), 3)
        for ejemplo in ejemplos:
            metodos = ejemplo["metodos"]
            self.assertEqual(set(metodos), {
                "perm2", "perm3", "perm4", "scan", "bkt", "fqt1", "fqt2", "fqt4", "fhfqt1", "fhfqt2", "fhfqt3", "fhfqt4",
            })
            limites = [f"r{i}" for i in range(4)]
            limites.extend(f"k{i+1}" for i in range(len(ejemplo["palabras"])))
            claves = {f"{i}-{lim}" for i in range(len(ejemplo["consultas"])) for lim in limites}
            for nombre, series in metodos.items():
                perm = nombre.startswith("perm")
                self.assertEqual(set(series), claves | ({"node", "order"} if perm else {"node"}))
                if perm:
                    p = int(nombre[-1])
                    self.assertEqual(len(series["order"]), len(ejemplo["consultas"]))
                    for fila in series["node"]:
                        self.assertEqual(sorted(fila), list(range(p)))
                    for consulta, (rangos, puntajes) in enumerate(series["order"]):
                        esperado = sorted(
                            ([i, sum((a-b)**2 for a, b in zip(rangos, fila, strict=True))]
                             for i, fila in enumerate(series["node"], 1)),
                            key=lambda par: (par[1], par[0]),
                        )
                        self.assertEqual(puntajes, esperado)
                        pasos = series[f"{consulta}-k1"]
                        self.assertEqual(pasos[p][1], "Rank")
                        self.assertEqual([s[2] for s in pasos[p+1:]], [i for i, _ in esperado])
                for clave in claves:
                    self.assertEqual(series[clave][-1][5], metodos["scan"][clave][-1][5])
                    for nodo, accion, _, valor, radio, _ in series[clave]:
                        self.assertIn(nodo, range(len(series["node"])))
                        if accion == "Prune":
                            self.assertGreater(valor, radio)


class ResultadosPublicados(unittest.TestCase):
    def test_conserva_cada_valor_de_las_tablas(self):
        mediciones = {m["id"]: m for m in resultados.reunir()}
        self.assertEqual({k: len(m["filas"]) for k, m in mediciones.items()},
                         {"fqt": 80, "matriz": 560, "costo": 144, "permutantes": 176, "altura": 120, "terminos": 10, "grafos": 60,
                          "nsw": 42, "kdtree": 60, "copias": 18})
        for m in mediciones.values():
            claves = [(f["n"], f["idioma"], f["consulta"], f["metodo"]) for f in m["filas"]]
            self.assertEqual(len(set(claves)), len(claves))
            self.assertTrue(all((resultados.RAIZ / ruta).is_file() for ruta in [m["guia"], *m["tablas"]]))
            for f in m["filas"]:
                self.assertTrue(f.get("mediana") or f.get("media") or f.get("total"))
                if m["grupo"] == "Palabras":
                    self.assertEqual(f["aprox"], f["metodo"].startswith(("Completo", "Invertido")))
                else:
                    self.assertTrue(f["aprox"] == (f.get("recall") is not None and f["familia"] != "Exacto"))

    def test_une_las_tablas_de_documentos(self):
        mediciones = {m["id"]: m["filas"] for m in resultados.reunir()}

        def buscar(medicion, coleccion, caso, metodo, n=None):
            fila, = [f for f in mediciones[medicion] if (f["idioma"], f["consulta"], f["metodo"]) == (coleccion, caso, metodo)
                     and n in (None, f["n"])]
            return fila

        messirve = "MessIRve, español"
        casos = [
            (("altura", "Control", "radio 1", "FHFQT H=16"), dict(n=16384, mediana=1.107, construir=29.2011, mib=3971.0)),
            (("terminos", messirve, "todas", "BM25"), dict(n=160364, ndcg=0.350, mediana=0.620, p95=0.774, mib=73.1)),
            (("grafos", messirve, "2000 visitas", "HSP"), dict(n=160064, recall=92.7, construir=24.31, enlaces=23.4)),
            (("grafos", messirve, "2000 visitas", "Índice invertido, exacto"), dict(recall=100.0, mediana=1.182)),
            (("nsw", messirve, "4000 visitas", "NSW 12, inserta con 2000 visitas"), dict(recall=90.0, mediana=0.64, construir=33.9)),
            (("kdtree", messirve, "8 coordenadas", "kd-tree, dispersión"), dict(mediana=0.022, distancias=1.85, recall=0.0)),
            (("kdtree", messirve, "8 coordenadas", "Barrido, dispersión"), dict(mediana=0.573, distancias=100.0, recall=0.0)),
            (("copias", messirve, "5 palabras", "MinHash 32 × 4"), dict(n=160364, recall=73.2, jaccard5=98.0, total=2.33)),
            (("copias", messirve, "3 palabras", "MinHash 64 × 2", 80182), dict(recall=100.0, total=2.29, verificadas=507611)),
        ]
        for clave, esperado in casos:
            with self.subTest(clave):
                fila = buscar(*clave)
                self.assertEqual({k: fila[k] for k in esperado}, esperado)

    def test_lee_ambos_formatos_y_rechaza_columnas_nuevas(self):
        ancha = ("| N | Idioma | Consulta | Semillas | Barrido filtrado | BKT |\n| ---: | --- | --- | ---: | ---: | ---: |\n"
                 "| 10 | es | knn 1 | 5 | 2.5 / 3.5 · 40.0 % | **0.5** / 1.5 · 4.0 % |\n")
        filas = {f["metodo"]: f for f in resultados.leer(ancha)}
        self.assertEqual(set(filas), {"Filtrado", "BKT"})
        self.assertEqual([filas["BKT"][k] for k in ("n", "consulta", "mediana", "p95", "distancias")],
                         [10, "1 vecino", 0.5, 1.5, 4])
        larga = ("| Idioma | Consulta | Método | Mediana ms | Construir s |\n| --- | --- | --- | ---: | ---: |\n"
                 "| en | radio 2 | Filtrado | 3.0 | – |\n| en | radio 2 | FQT 64 | 2.0 | 1.5 |\n")
        barrido, indice = resultados.leer(larga, 100)
        self.assertEqual((barrido["n"], barrido["construir"], barrido["familia"]), (100, None, "Filtrado"))
        self.assertEqual((indice["construir"], indice["familia"], indice["p95"]), (1500, "FQT", None))
        with self.assertRaises(KeyError):
            resultados.leer(larga.replace("Mediana ms", "Otra"), 100)


class AlturaFija(unittest.TestCase):
    def test_lotes_y_candidatos(self):
        from laboratorio.buscar import buscar

        ruta = MOTOR.parents[2] / "ejemplos/fqt.txt"
        qs = ["ab", "zz", "", "ab"]
        for modo, valor in [("radio", 1), ("knn", 2)]:
            referencia = buscar(MOTOR, ruta, modo, valor, qs)
            for h in range(6):
                lote = buscar(MOTOR, ruta, modo, valor, qs, fhfqt=h)
                for r, ref in zip(lote, referencia, strict=True):
                    self.assertEqual(r.vecinos, ref.vecinos)
                    self.assertEqual(r.fqt.niveles, h)
                    self.assertEqual(r.fqt.distancias_construccion, 5*h)
                    self.assertLessEqual(r.fqt.candidatos_hoja, 5)
                self.assertEqual(lote[0].fqt, lote[-1].fqt)
                if modo == "radio" and h == 2:
                    self.assertEqual(lote[0].fqt.candidatos_hoja, 4)
                    self.assertEqual(lote[0].fqt.usos_cache_nivel, 2)

    def test_rechaza_alturas_imposibles_e_indices_simultaneos(self):
        from laboratorio.buscar import buscar

        ruta = MOTOR.parents[2] / "ejemplos/fqt.txt"
        for flags in [("--fhfqt", "-1"), ("--fhfqt", "6"), ("--fhfqt", "1", "--fqt", "1")]:
            p = subprocess.run([MOTOR, *flags, "radio", "1", ruta], input=b"ab\n", capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
        for opciones in [dict(fhfqt=-1), dict(fhfqt=0, bkt=True), dict(fhfqt=1, fqt=1)]:
            with self.assertRaises(ValueError):
                buscar(MOTOR, ruta, "radio", 1, ["ab"], **opciones)


class Permutantes(unittest.TestCase):
    def test_presupuesto_con_reusos_y_perdida_de_recall(self):
        from laboratorio.buscar import buscar
        from laboratorio.experimento_permutantes import recall

        ruta = MOTOR.parents[2] / "ejemplos/animales.txt"
        ref, = buscar(MOTOR, ruta, "knn", 3, ["palo"])
        for b, ids, d, proporcion in [(3, [7, 3, 5], 5, 2/3), (5, [7, 3, 1], 6, 1), (9, [7, 3, 1], 7, 1)]:
            r, = buscar(MOTOR, ruta, "knn", 3, ["palo"], permutantes=(3, b))
            self.assertEqual([v.id for v in r.vecinos], ids)
            self.assertEqual((r.permutantes.comparaciones, r.evaluaciones), (7, d))
            self.assertEqual(recall(ref.vecinos, r.vecinos), proporcion)
        self.assertIsNone(recall((), ()))

    def test_radio_duplicados_vacios_y_presupuesto_completo(self):
        from laboratorio.buscar import buscar
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as temp:
            ruta = Path(temp) / "palabras.txt"
            for texto in ["", '\nñ\nñ\nniño\na,"b"\n']:
                ruta.write_text(texto, encoding="utf-8")
                for modo, valor in [("radio", 0), ("radio", 1), ("knn", 10)]:
                    qs = ["ñ", "", 'a,"b"', "ausente"]
                    ref = buscar(MOTOR, ruta, modo, valor, qs)
                    lote = buscar(MOTOR, ruta, modo, valor, qs, permutantes=(3, 99))
                    for r, exacto in zip(lote, ref, strict=True):
                        self.assertEqual(r.vecinos, exacto.vecinos)
                        self.assertEqual(r.evaluaciones, exacto.evaluaciones)

    def test_argumentos_invalidos(self):
        from laboratorio.buscar import buscar

        ruta = MOTOR.parents[2] / "ejemplos/fqt.txt"
        for flags in [("0", "1"), ("3", "0"), ("6", "1"), ("2", "-1"), ("2", "3", "--bkt")]:
            p = subprocess.run([MOTOR, "--permutantes", *flags, "radio", "1", ruta],
                               input=b"ab\n", capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
        for otros in [dict(bkt=True), dict(fqt=1), dict(fhfqt=0)]:
            with self.assertRaises(ValueError):
                buscar(MOTOR, ruta, "radio", 1, ["ab"], permutantes=(2, 3), **otros)

    def test_distribucion_de_distancias_contra_calculo_directo(self):
        def lev(a, b):
            fila = list(range(len(b) + 1))
            for i, x in enumerate(a, 1):
                previa, fila = fila, [i]
                for j, y in enumerate(b, 1):
                    fila.append(min(previa[j] + 1, fila[-1] + 1, previa[j-1] + (x != y)))
            return fila[-1]

        palabras = [a + b + c for a in ("p", "ma", "niñ") for b in "aeiou" for c in ("", "s", "tos", "ción")]
        consultas = ["pato", "niñas", "macion"]
        muestra = 30
        with TemporaryDirectory() as carpeta:
            r = distancias.medir(MOTOR, carpeta, palabras, consultas, muestra=muestra, semilla=7)
            lineas = (Path(carpeta) / "muestra.txt").read_text(encoding="utf-8").splitlines()
        resto, pivotes = lineas[:muestra], lineas[muestra:]
        directas = [lev(q, w) for q in consultas for w in resto]
        todas = r["todas"]
        self.assertAlmostEqual(todas["media"], fmean(directas))
        self.assertAlmostEqual(todas["rho"], fmean(directas) ** 2 / (2 * pvariance(directas)))
        for d, porcentaje in enumerate(todas["histograma"]):
            self.assertAlmostEqual(porcentaje, 100 * directas.count(d) / len(directas))
        for (cantidad, radio), porcentaje in todas["quedan"].items():
            quedan = sum(all(abs(lev(q, p) - lev(w, p)) <= radio for p in pivotes[:cantidad])
                         for q in consultas for w in resto)
            self.assertAlmostEqual(porcentaje, 100 * quedan / len(directas))
        for radio, porcentaje in todas["longitud"].items():
            quedan = sum(abs(len(q) - len(w)) <= radio for q in consultas for w in resto)
            self.assertAlmostEqual(porcentaje, 100 * quedan / len(directas))
        self.assertEqual(sum(g["consultas"] for g in r["largos"].values()), len(consultas))

    def test_calidad_de_permutantes_contra_barrido(self):
        exacta = (Vecino(1, "casa", 0), Vecino(2, "cosa", 1))
        otra = (Vecino(1, "casa", 0), Vecino(3, "masa", 1))
        lejana = (Vecino(1, "casa", 0), Vecino(4, "perro", 5))
        self.assertEqual(permutantes_escala.recall(exacta, otra), 0.5)
        self.assertEqual(permutantes_escala.igual_de_cerca(exacta, otra), 1)
        self.assertEqual(permutantes_escala.igual_de_cerca(exacta, lejana), 0.5)
        self.assertIsNone(permutantes_escala.igual_de_cerca((), otra))
        palabras = [a + b + c for a in ("p", "ma", "ni") for b in "aeiou" for c in ("", "s", "tos")]
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "palabras.txt"
            ruta.write_text("\n".join(palabras) + "\n", encoding="utf-8", newline="\n")
            filas = permutantes_escala.comparar(MOTOR, ruta, "radio", 1, ["pa"], ["matos", "nis"],
                                                [("uno", {"permutantes": (4, 1)}),
                                                 ("todos", {"permutantes": (4, len(palabras))}),
                                                 ("uno", {"invertido": (4, 2, 1)}),
                                                 ("todos", {"invertido": (4, 2, len(palabras))})])
        calidad = [f[1:3] for f in filas]
        self.assertEqual(calidad[:3] + calidad[4::2], [(1, 1)] * 5)
        self.assertLess(calidad[3][0], 1)
        self.assertLess(calidad[5][0], 1)

    def test_fqt_a_escala_coincide_con_el_barrido(self):
        palabras = [a + b + c for a in ("p", "ma", "ni") for b in "aeiou" for c in ("", "s", "tos")]
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "palabras.txt"
            ruta.write_text("\n".join(palabras) + "\n", encoding="utf-8", newline="\n")
            for turno, (modo, valor) in enumerate(fqt_escala.MODOS):
                salidas = fqt_escala.comparar(MOTOR, ruta, modo, valor, ["pa"], ["matos", "nis"],
                                              {"BKT": {"bkt": True}, "FQT 2": {"fqt": 2}}, turno)
                self.assertEqual(list(salidas), ["BKT", "FQT 2"])
                self.assertEqual([len(filas) for filas in salidas.values()], [2, 2])
            # Un método aproximado sí difiere y debe detener la medición.
            with self.assertRaisesRegex(ValueError, "difiere"):
                fqt_escala.comparar(MOTOR, ruta, "radio", 2, [], ["matos"], {"Aproximado": {"permutantes": (4, 1)}})

    def test_tramos_coinciden_con_el_costo_total(self):
        costos = {"barrido": (0, 10), "medio": (50, 4), "caro": (200, 1), "inutil": (300, 5)}
        cortes = amortizar.tramos(costos)
        self.assertEqual(cortes, [(1, "barrido"), (9, "medio"), (51, "caro")])
        for consultas in range(1, 120):
            elegido = [m for desde, m in cortes if desde <= consultas][-1]
            totales = {m: c + consultas * t for m, (c, t) in costos.items()}
            self.assertEqual(totales[elegido], min(totales.values()))
        self.assertEqual(amortizar.describir(cortes), "barrido hasta 8, medio hasta 50, caro desde 51")
        self.assertEqual(amortizar.describir([(1, "barrido")]), "barrido siempre")
        self.assertEqual(amortizar.equilibrio((50, 4), (0, 10)), 9)
        self.assertEqual(amortizar.equilibrio((1, 4), (0, 10)), 1)
        self.assertIsNone(amortizar.equilibrio((50, 10), (0, 10)))

    def test_indice_invertido_y_parametros(self):
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "palabras.txt"
            ruta.write_text("aa\nab\nac\nbb\naa\n", encoding="utf-8", newline="\n")
            r, vacia = buscar(MOTOR, ruta, "radio", 1, ["ab", "zzzz"], invertido=(3, 2, 5))
            self.assertEqual([v.id for v in r.vecinos], [2, 1, 3, 4, 5])
            self.assertEqual((r.invertido.referencias, r.invertido.candidatos, r.evaluaciones), (3, 5, 8))
            self.assertEqual(vacia.vecinos, ())
            for opciones in (["0", "1", "1"], ["3", "x", "1"], ["2", "3", "1"], ["9", "1", "1"]):
                p = subprocess.run([MOTOR, "--invertido", *opciones, "radio", "1", ruta],
                                   input=b"ab\n", capture_output=True)
                self.assertEqual(p.returncode, 2)
            with self.assertRaises(ValueError):
                buscar(MOTOR, ruta, "radio", 1, ["ab"], invertido=(3, 2, 1), bkt=True)

    def test_documentos_contra_puntaje_directo_y_medidas_de_calidad(self):
        textos = ["casa azul casa", "perro azul", "", "casa roja y perro", "azul azul azul mar"]
        listas = [t.split() for t in textos]
        media = sum(map(len, listas)) / len(textos)
        consultas = ["casa azul", "mar", "nada", "perro perro"]
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "documentos.txt"
            ruta.write_text("\n".join(textos) + "\n", encoding="utf-8", newline="\n")
            respuestas = documentos.buscar(MOTOR, ruta, "bm25", 10, consultas)
            for modelo, k in (("otro", "3"), ("bm25", "0")):
                p = subprocess.run([MOTOR, "documentos", modelo, k, ruta], input=b"a\n", capture_output=True)
                self.assertEqual(p.returncode, 2)
        for consulta, respuesta in zip(consultas, respuestas, strict=True):
            directos = []
            for i, doc in enumerate(listas, 1):
                puntaje = 0
                for t in consulta.split():
                    df = sum(t in d for d in listas)
                    tf = doc.count(t)
                    if tf:
                        largo = 0.25 + 0.75 * len(doc) / media
                        puntaje += log(1 + (len(listas) - df + 0.5) / (df + 0.5)) * tf * 2.2 / (tf + 1.2 * largo)
                if puntaje:
                    directos.append((-puntaje, i))
            self.assertEqual([d for d, _ in respuesta.documentos], [i for _, i in sorted(directos)])
            for (_, a), (b, _) in zip(respuesta.documentos, sorted(directos), strict=True):
                self.assertAlmostEqual(a, -b)
        self.assertEqual(respuestas[2].documentos, ())
        self.assertEqual(documentos.calidad([7, 3], {7}), (1, 1, 1, 1))
        self.assertEqual(documentos.calidad([], {7}), (0, 0, 0, 0))
        ndcg, mrr, r10, r100 = documentos.calidad([1, 2, 3, *range(10, 18), 4], {3, 4})
        self.assertAlmostEqual(ndcg, 0.5 / (1 + 1 / 1.584962500721156))
        self.assertEqual((mrr, r10, r100), (1 / 3, 0.5, 1))

    def test_documentos_parecidos_omiten_la_consulta(self):
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "documentos.txt"
            ruta.write_text("casa azul\nperro rojo\n\ncasa azul\nperro azul\n", encoding="utf-8")
            uno, vacio = documentos.buscar(MOTOR, ruta, None, 10, ["1", "3"])
            self.assertEqual([d for d, _ in uno.documentos], [4, 5])
            self.assertAlmostEqual(uno.documentos[0][1], 1)
            self.assertEqual((uno.coincidentes, vacio.documentos), (2, ()))
            for k, entrada in (("3", b"0\n"), ("3", b"6\n"), ("3", b"a\n"), ("0", b"1\n")):
                p = subprocess.run([MOTOR, "parecidos", k, ruta], input=entrada, capture_output=True)
                self.assertEqual(p.returncode, 2)
            datos = Path(carpeta) / "a.json"
            datos.write_text(json.dumps({"data": [{"paragraphs": [{"context": t} for t in ts]}
                                                  for ts in (["x", "y"], ["x", "z"])]}), encoding="utf-8")
            self.assertEqual(parecidos.de_preguntas(datos),
                             {"x": ("a.json", 0), "y": ("a.json", 0), "z": ("a.json", 1)})
        self.assertEqual(parecidos.elegir(["a", "b", "a"], 5, 1), [1, 3])
        self.assertEqual(parecidos.aciertos(["a", "b", "a", "a"], 1, [3, 2]), (True, 0.5))
        self.assertEqual(parecidos.aciertos(["a", "a"], 1, []), (False, 0))

    def test_copias_y_versiones(self):
        ejemplo = MOTOR.parents[2] / "ejemplos/copias.txt"
        parejas, medida = copias.detectar(MOTOR, ejemplo, 3, 0.2)
        self.assertEqual(parejas, {(1, 2): (1, True), (1, 3): (1 / 3, False), (2, 3): (1 / 3, False)})
        self.assertEqual((medida.total, medida.candidatas), (4, 3))
        self.assertEqual(copias.detectar(MOTOR, ejemplo, 9, 0.2)[0], {(1, 2): (1, True)})
        for ancho, umbral in (("0", "0.5"), ("3", "0"), ("3", "1.1"), ("3", "nan"), ("a", "1")):
            p = subprocess.run([MOTOR, "copias", ancho, umbral, ejemplo], capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
        azar = Random(1)
        self.assertEqual(copias.alterar("Uno, dos. Tres.", 0, [], azar), "UNO; DOS. TRES.")
        self.assertEqual(copias.alterar("Uno, dos. Tres.", None, [], azar), "Tres. Uno, dos.")
        cambiado = copias.alterar("a " * 1000, 1, ["x"], azar).split()
        self.assertTrue(0 < cambiado.count("a") < 500 and cambiado.count("x") > 500)
        with TemporaryDirectory() as carpeta:
            textos = {" ".join(f"{letra}{i}" for i in range(30)) + ". " + " ".join(f"{letra}{i}" for i in range(30, 60)): letra
                      for letra in "xyz"}
            hallazgos, costos = copias.evaluar(MOTOR, carpeta, "Prueba", textos, (3,), 2, 1)
        self.assertEqual((len(hallazgos), len(costos)), (3, 1))
        self.assertTrue(hallazgos[0].startswith("| Prueba | 3 | 0.3 | 100.0 % |"))
        self.assertTrue(hallazgos[0].endswith("| 0 de 0 | 0 |"))

    def test_vectores_reducidos(self):
        ejemplo = MOTOR.parents[2] / "ejemplos/documentos.txt"
        for proyeccion in vectores.PROYECCIONES:
            barrido, arbol = (vectores.vecinos(MOTOR, ejemplo, m, proyeccion, 3, 4, range(1, 6))
                              for m in ("barrido", "kdtree"))
            self.assertEqual([x.documentos for x in barrido], [x.documentos for x in arbol])
        self.assertEqual(vectores.vecinos(MOTOR, ejemplo, "kdtree", "dispersion", 2, 3, [1])[0].documentos[0][0], 5)
        solo = vectores.vecinos(MOTOR, ejemplo, "kdtree", "terminos", 2, 3, [1])[0]
        self.assertEqual((solo.documentos, solo.evaluaciones, solo.vectores), ((), 0, 1))
        for metodo, proyeccion, d, k, entrada in (
                ("otro", "terminos", "2", "1", b"1\n"), ("kdtree", "otra", "2", "1", b"1\n"),
                ("kdtree", "terminos", "0", "1", b"1\n"), ("kdtree", "terminos", "2", "0", b"1\n"),
                ("kdtree", "terminos", "2", "1", b"6\n"), ("barrido", "terminos", "2", "1", b"0\n")):
            p = subprocess.run([MOTOR, "vectores", metodo, proyeccion, d, k, ejemplo], input=entrada, capture_output=True)
            self.assertEqual(p.returncode, 2)
        self.assertEqual(vectores.recall([(1, 0.5), (2, 0.4)], [(2, 0.1), (3, 0.2)]), 0.5)
        self.assertEqual(vectores.recall([], []), 1)

    def test_minhash_solo_devuelve_parejas_exactas(self):
        ejemplo = MOTOR.parents[2] / "ejemplos/copias.txt"
        parejas, medida = minhash.proponer(MOTOR, ejemplo, 3, 0.2, 256, 1)
        self.assertEqual(parejas, {p: j for p, (j, _) in copias.detectar(MOTOR, ejemplo, 3, 0.2)[0].items()})
        self.assertEqual((medida.total, medida.candidatas), (4, 3))
        self.assertEqual(minhash.proponer(MOTOR, ejemplo, 3, 0.9, 1, 64)[0], {(1, 2): 1})
        for args in (("0", "0.5", "1", "1"), ("3", "0", "1", "1"), ("3", "0.5", "0", "1"),
                     ("3", "0.5", "1", "a"), ("3", "0.5", "4097", "1")):
            p = subprocess.run([MOTOR, "minhash", *args, ejemplo], capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
        self.assertAlmostEqual(minhash.esperado(0.5, 2, 1), 0.75)
        exactas = {(1, 2): 1.0, (1, 3): 0.4}
        self.assertEqual(minhash.comparar(exactas, {(1, 2): 1.0}, 1, 1),
                         ["50.0 % (70.0 %)", "100.0 % (100.0 %)", "100.0 % (100.0 %)"])
        with self.assertRaises(ValueError):
            minhash.comparar(exactas, {(2, 3): 0.5}, 1, 1)

    def test_grafos_con_presupuesto_completo_son_exactos(self):
        ejemplo = MOTOR.parents[2] / "ejemplos/documentos.txt"
        consultas = ["espacios métricos", "el café", "nada"]
        exactos = documentos.buscar(MOTOR, ejemplo, "tfidf", 3, consultas)
        visitas = grafos.recorrer(MOTOR, ejemplo, 3, (1, 2), 3, (2, 5), consultas)
        self.assertEqual(list(visitas), [(g, p) for g in ("hsp", "knn-1", "knn-2") for p in (2, 5)])
        for (_, presupuesto), r in visitas.items():
            self.assertEqual([v.evaluaciones for v in r], [presupuesto] * 3)
            if presupuesto == 5:
                self.assertEqual([[d for d, _ in v.documentos] for v in r],
                                 [[d for d, _ in e.documentos] for e in exactos])
        for args in (("0", "1", "1", "1"), ("1", "1,", "1", "1"), ("1", "1", "0", "1"), ("1", "1", "1", "1,0")):
            p = subprocess.run([MOTOR, "grafos", *args, ejemplo], input=b"a\n", capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
        visitas = grafos.ejecutar(MOTOR, ["nsw", "1,2", "3", "azar"], ejemplo, 3, (2, 5), consultas)
        self.assertEqual(list(visitas), [(g, p) for g in ("nsw-1-3", "nsw-2-3") for p in (2, 5)])
        for (_, presupuesto), r in visitas.items():
            if presupuesto == 5:
                self.assertEqual([[d for d, _ in v.documentos] for v in r],
                                 [[d for d, _ in e.documentos] for e in exactos])
        for args in (("1", "1", "otro", "1", "1"), ("0", "1", "azar", "1", "1"), ("1", "0", "orden", "1", "1")):
            p = subprocess.run([MOTOR, "nsw", *args, ejemplo], input=b"a\n", capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (2, b""))
        with TemporaryDirectory() as carpeta:
            textos = [f"tema{i % 3} palabra{i}" for i in range(12)]
            filas, _ = nsw.evaluar(MOTOR, carpeta, "Prueba", textos, 2, 1)
        self.assertEqual(len(filas), 6)
        self.assertTrue(all(f.count("100.0 %") == 3 for f in filas))
        dentro, fuera = grafos.separar(list("abcdef"), 2, 1)
        self.assertEqual((len(dentro), sorted(dentro + fuera)), (4, list("abcdef")))

    def test_lectura_de_colecciones(self):
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "scifact.tar.gz"
            datos = {"corpus.jsonl": [{"doc_id": 90, "title": "Uno", "abstract": ["a\n", "b"]},
                                      {"doc_id": 7, "title": "Dos", "abstract": []}],
                     "claims_dev.jsonl": [{"claim": "algo", "cited_doc_ids": [7]}]}
            with tarfile.open(ruta, "w:gz") as archivo:
                for nombre, filas in datos.items():
                    texto = "\n".join(map(json.dumps, filas)).encode()
                    info = tarfile.TarInfo(f"data/{nombre}")
                    info.size = len(texto)
                    archivo.addfile(info, io.BytesIO(texto))
            self.assertEqual(documentos.scifact(ruta), (["Uno a b", "Dos"], ["algo"], [{2}]))
            parrafos = [Path(carpeta) / n for n in ("dev.json", "train.json")]
            for r, textos in zip(parrafos, (["x", "y"], ["y", "z"]), strict=True):
                r.write_text(json.dumps({"data": [{"paragraphs": [
                    {"context": t, "qas": [{"question": f"¿{t}?"}]} for t in textos]}]}), encoding="utf-8")
            self.assertEqual(documentos.parrafos([("q", "a"), ("q", "b"), ("r", "b")], [("s", "c\n"), ("t", "a")]),
                             (["a", "b", "c"], ["q", "r"], [{1, 2}, {2}]))
            self.assertEqual(documentos.preguntas(*parrafos), (["x", "y", "z"], ["¿x?", "¿y?"], [{1}, {2}]))
