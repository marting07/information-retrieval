import hashlib
import io
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from laboratorio import corpus
from laboratorio.experimento_corpus import consultas


class Corpus(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.ruta = Path(temporal.name)

    def test_normalizacion_filtros_desempate_y_frecuencias(self):
        palabras, perfil = corpus.preparar([
            "NIÑO 4", "nin\u0303o 2", "nino 5", "café 5", "A 1", "a" * 33 + " 1",
            "can't 2", "co-op 1", "abc2 1", "\u0430bc 1", "Árbol 1",
        ])
        self.assertEqual(palabras, ["niño", "café", "nino", "árbol"])
        self.assertEqual(perfil["filas"], 11)
        self.assertEqual(perfil["apariciones"], 17)
        self.assertEqual(perfil["fusionadas"], 1)
        self.assertEqual(perfil["excluidas_alfabeto"], 4)
        self.assertEqual(perfil["excluidas_longitud"], 2)
        self.assertEqual(perfil["longitudes"], {4: 3, 5: 1})

    def test_rechaza_conteos_invalidos_y_corpus_vacios(self):
        for linea in ("", "test", "test -1", "test 0", "test 1.5", "a 2", "1 2"):
            with self.subTest(linea=linea), self.assertRaises(ValueError):
                corpus.preparar([linea])

    def test_no_sobrescribe_ni_acepta_enlaces_al_repositorio(self):
        ruta = self.ruta / "datos"
        corpus.guardar(ruta, b"abc")
        corpus.guardar(ruta, b"abc")
        with self.assertRaises(ValueError):
            corpus.guardar(ruta, b"def")
        self.assertEqual(ruta.read_bytes(), b"abc")
        enlace = self.ruta / "alias"
        enlace.symlink_to(corpus.RAIZ, target_is_directory=True)
        with self.assertRaises(ValueError):
            corpus.externo(enlace / "datos")

    @patch("laboratorio.corpus.urlopen")
    def test_descarga_verificada_y_reutilizacion_sin_red(self, abrir):
        datos = b"Casa 2\nPERRO 3\n"
        salida = b"perro\ncasa\n"

        def firma(b):
            return len(b), hashlib.sha256(b).hexdigest()

        with patch.dict(corpus.FUENTES, {"es": firma(datos)}), \
                patch.dict(corpus.NORMALIZADOS, {"es": firma(salida)}):
            with self.assertRaises(FileNotFoundError):
                corpus.obtener(self.ruta, "es", False)
            abrir.assert_not_called()
            for b in (datos[:-1], datos + b"x", datos.upper(), datos):
                abrir.return_value = io.BytesIO(b)
                abrir.return_value.geturl = lambda: corpus.url("es")
                if b != datos:
                    with self.assertRaises(ValueError):
                        corpus.obtener(self.ruta, "es", True)
                    self.assertEqual(list(self.ruta.iterdir()), [])
            perfil = corpus.procesar(self.ruta, "es", True)
            abrir.reset_mock()
            self.assertEqual(perfil, corpus.procesar(self.ruta, "es", False))
            abrir.assert_not_called()
            self.assertEqual((self.ruta / "es.txt").read_bytes(), salida)

    def test_consultas_alternas_sin_repeticion(self):
        palabras = ["planta", "tomate", "alfombra", "pintura", "canelo", "ventana"]
        lote = consultas(palabras, pares=3)
        self.assertEqual(lote, consultas(palabras, pares=3))
        self.assertEqual(len(set(lote)), 6)
        self.assertTrue(set(lote[::2]).issubset(palabras))
        self.assertTrue(set(lote[1::2]).isdisjoint(palabras))
        with self.assertRaises(ValueError):
            consultas(palabras, pares=4)
