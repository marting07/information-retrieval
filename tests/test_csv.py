import unittest

from laboratorio.demo import Resultado, leer_csv

CABECERA = "query_id,rank,item_id,distance,elapsed_ns,evaluations\n"


class LecturaCSV(unittest.TestCase):
    def test_conserva_columnas_y_unicode(self):
        self.assertEqual(
            leer_csv(CABECERA + '"a,b",1,niño,0.25,500,2\n'),
            [Resultado("a,b", 1, "niño", 0.25, 500, 2)],
        )

    def test_admite_cabecera_sin_filas(self):
        self.assertEqual(leer_csv(CABECERA), [])

    def test_rechaza_datos_incompletos(self):
        for texto in ["", "otra,cabecera\n", CABECERA + "x,1\n",
                      CABECERA + "a,1,b,0,abc,2\n"]:
            with self.subTest(texto=texto), self.assertRaises(ValueError):
                leer_csv(texto)


class LecturaBusqueda(unittest.TestCase):
    def test_respuestas_vacias_y_orden(self):
        from laboratorio.buscar import CABECERA as COLUMNAS, leer

        cabecera = ",".join(COLUMNAS) + "\n"
        vacia = "1,0,,,,1,2,3\n"
        primera = "1,1,2,casa,0,1,2,3\n"
        self.assertEqual(leer(cabecera + vacia, 1)[0].vecinos, ())
        for filas in ["", vacia + primera, primera + primera, "2,0,,,,1,2,3\n",
                      primera + "1,2,1,cosa,1,9,2,3\n"]:
            with self.subTest(filas=filas), self.assertRaises(ValueError):
                leer(cabecera + filas, 1)


class LecturaPermutantes(unittest.TestCase):
    def test_contadores_y_filas_vacias(self):
        from laboratorio.buscar import CABECERA as COLUMNAS, EXTRA_PERM, leer

        cabecera = ",".join(COLUMNAS + EXTRA_PERM) + "\n"
        datos = "1,0,,,,99,5,1,100,21,256,3,7,3,1\n"
        r, = leer(cabecera + datos, 1, permutantes=True)
        self.assertEqual((r.vecinos, r.permutantes.candidatos), ((), 3))
        for fila in [datos.replace("99,5", "99,4"), datos.replace(",21,", ",20,"),
                     datos.replace("7,3,1", "7,3,4")]:
            with self.assertRaises(ValueError):
                leer(cabecera + fila, 1, permutantes=True)
