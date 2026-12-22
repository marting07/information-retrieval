import subprocess
import unittest
from pathlib import Path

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
