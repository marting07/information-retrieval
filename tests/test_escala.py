import sqlite3
import unittest
from contextlib import closing, redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from laboratorio import escala
from laboratorio.informe_escala import generar, latencia, resumir


class Escala(unittest.TestCase):
    def setUp(self):
        directorio = TemporaryDirectory()
        self.addCleanup(directorio.cleanup)
        self.ruta = Path(directorio.name)
        self.base = self.ruta / "prueba.sqlite"
        self.plan = escala.Plan(tamanos=(30,), idiomas=("es",), semillas=(17,),
                                modos=(("radio", 1),), consultas=4, bloque=2,
                                repeticiones=1, calentamiento=2, reserva=0)
        self.palabras = ["pintura" + chr(97 + i // 10) + chr(97 + i % 10) for i in range(40)]

    def test_matriz_y_reserva(self):
        plan = escala.PLANES["completo"]
        tareas = list(plan.tareas())
        self.assertEqual(len(set(tareas)), 5600)
        self.assertEqual(len(tareas), 5600)
        h, lote = escala.consultas(self.palabras, self.plan)
        _, otro = escala.consultas(self.palabras, replace(self.plan, reserva=4))
        self.assertEqual(len(set(h + lote + otro)), 10)
        self.assertTrue(set(lote[::2]).issubset(self.palabras[:30]))
        self.assertTrue(set(lote[1::2]).isdisjoint(self.palabras))
        self.assertEqual((h, lote), escala.consultas(self.palabras, self.plan))

    def test_firma_rechaza_cambio_de_motor_o_plan(self):
        motor = self.ruta / "ejemplo"
        motor.write_bytes(b"ejemplo")
        with closing(sqlite3.connect(self.base)) as db:
            escala.abrir(db, escala.identidad(motor, self.plan))
            with self.assertRaises(ValueError):
                escala.abrir(db, escala.identidad(motor, replace(self.plan, semillas=(18,))))
            motor.write_bytes(b"otro")
            with self.assertRaises(ValueError):
                escala.abrir(db, escala.identidad(motor, self.plan))

    def test_interrumpir_reabrir_reanudar_y_detectar_corrupcion(self):
        bloque = dict(medidas=[[20, 10, 3, 2], [60, 30, 9, 4]], rss_max_bytes=None,
                      construccion_ns=61, construccion_distancias=30, indice_bytes=50)
        corpus = {"es": (self.palabras, [], [])}
        with patch.object(escala, "preparar", return_value=corpus), \
                patch.object(escala, "medir", side_effect=[bloque, KeyboardInterrupt, bloque]) as medir, \
                redirect_stdout(StringIO()):
            with closing(sqlite3.connect(self.base)) as db:
                escala.abrir(db, "protocolo")
                with self.assertRaises(KeyboardInterrupt):
                    escala.ejecutar(db, None, self.ruta, self.plan)
            with closing(sqlite3.connect(self.base)) as db:
                escala.abrir(db, "protocolo")
                anterior = escala.leer(db, self.plan)
                self.assertEqual(len(anterior), 1)
                self.assertEqual(list(resumir(self.plan, anterior)), [])
                escala.ejecutar(db, None, self.ruta, self.plan, limite=1)
                escala.ejecutar(db, None, self.ruta, self.plan)
                self.assertEqual([c.args[2][-1] for c in medir.call_args_list], [0, 2, 2])
                datos = escala.leer(db, self.plan)
                self.assertEqual(len(datos), 2)
                self.assertEqual(anterior.items() <= datos.items(), True)
                fila, = resumir(self.plan, datos)
                self.assertEqual(fila["evitadas_pct"], 80)
                self.assertEqual(fila["amortizacion"], 4)
                self.assertEqual(fila["observaciones"], 4)
                generar(self.ruta, "prueba", self.plan, datos)
                self.assertIn("2 de 2", (self.ruta / "informe.md").read_text())
                db.execute("UPDATE bloques SET datos='{}'")
                with self.assertRaises(ValueError):
                    escala.leer(db, self.plan)

    def test_lector_con_escritor_y_reversion_de_transaccion(self):
        with closing(sqlite3.connect(self.base)) as db, closing(sqlite3.connect(self.base)) as otro:
            escala.abrir(db, "protocolo")
            with self.assertRaises(KeyboardInterrupt), escala.transaccion(db):
                db.execute("INSERT INTO bloques VALUES ('x', 'y', 'z')")
                self.assertEqual(escala.leer(otro, self.plan), {})
                raise KeyboardInterrupt
            self.assertEqual(escala.leer(db, self.plan), {})

    def test_percentil_y_tasa(self):
        self.assertEqual(latencia([i * 1000000 for i in range(1, 21)]), (10.5, 19, 95.24))
