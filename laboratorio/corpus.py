"""Prepara las listas bilingües de FrequencyWords fuera del repositorio."""

import argparse
import hashlib
import json
import unicodedata
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

RAIZ = Path(__file__).resolve().parents[1]
REVISION = "525f9b560de45753a5ea01069454e72e9aa541c6"
LICENCIA = "https://creativecommons.org/licenses/by-sa/4.0/"
FUENTES = {
    "es": (14_547_688, "b4794c425f3500c21a0ff9367175e36795a978c928a36670e9ad6ae206fb7728"),
    "en": (19_977_552, "7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506"),
}

NORMALIZADOS = {
    "es": (9_794_457, "23c6308aff82548d4d22cc865f46f908049032c73782a53c03fdda9a7eaddabb"),
    "en": (9_712_700, "0380e7cbb7b9a91241613e1a7cc67a18eee40c834b13d1f813597fe0c7ed5ad5"),
}


def url(idioma):
    return (f"https://raw.githubusercontent.com/hermitdave/FrequencyWords/{REVISION}"
            f"/content/2018/{idioma}/{idioma}_full.txt")


def externo(directorio):
    ruta = directorio.expanduser().resolve()
    if ruta.is_relative_to(RAIZ):
        raise ValueError("Selecciona un directorio de corpus fuera del repositorio")
    return ruta


def huella(ruta):
    with ruta.open("rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").hexdigest()


def verificar(ruta, tamano, sha):
    if ruta.is_symlink() or ruta.stat().st_size != tamano or huella(ruta) != sha:
        raise ValueError(f"Tamaño o SHA-256 incorrecto en {ruta.name}")


def obtener(directorio, idioma, descargar):
    destino = directorio / f"{idioma}.raw"
    tamano, sha = FUENTES[idioma]
    if destino.exists() or not descargar:
        verificar(destino, tamano, sha)
        return destino
    # Publicar la copia solo después de verificar la descarga íntegra.
    with NamedTemporaryFile(dir=directorio) as temporal:
        with urlopen(url(idioma), timeout=90) as respuesta:
            if respuesta.geturl() != url(idioma):
                raise ValueError("Origen inesperado")
            faltan = tamano
            while bloque := respuesta.read(65536):
                faltan -= len(bloque)
                if faltan < 0:
                    raise ValueError("La descarga supera el tamaño esperado")
                temporal.write(bloque)
        temporal.flush()
        verificar(Path(temporal.name), tamano, sha)
        destino.hardlink_to(temporal.name)
    return destino


def normalizar(texto):
    palabra = unicodedata.normalize("NFC", texto.casefold())
    if not palabra.isalpha() or not all(
        c.isascii() or unicodedata.name(c, "").startswith("LATIN ") for c in palabra
    ):
        return None
    return palabra


def preparar(lineas):
    frecuencias = Counter()
    filas = filtro = longitud = 0
    for filas, linea in enumerate(lineas, 1):
        texto, separador, numero = linea.rstrip("\r\n").rpartition(" ")
        if not separador or not texto or not numero.isascii() or not numero.isdecimal() or int(numero) < 1:
            raise ValueError(f"Registro inválido en la línea {filas}")
        palabra = normalizar(texto)
        if palabra is None:
            filtro += 1
        elif not 2 <= len(palabra) <= 32:
            longitud += 1
        else:
            frecuencias[palabra] += int(numero)
    if not frecuencias:
        raise ValueError("El corpus no contiene palabras admisibles")
    # Los empates por frecuencia se resuelven por escalares Unicode.
    orden = sorted(frecuencias, key=lambda w: (-frecuencias[w], w))
    perfil = dict(
        filas=filas, excluidas_alfabeto=filtro, excluidas_longitud=longitud,
        fusionadas=filas-filtro-longitud-len(orden), distintas=len(orden),
        apariciones=sum(frecuencias.values()), frecuencia_uno=sum(v == 1 for v in frecuencias.values()),
        no_ascii=sum(not w.isascii() for w in orden),
        longitud_media=round(sum(map(len, orden)) / len(orden), 3),
        longitudes=dict(sorted(Counter(map(len, orden)).items())),
    )
    return orden, perfil


def guardar(ruta, contenido):
    # Repetir la preparación es seguro. Nunca sustituir archivos ajenos.
    if ruta.exists():
        verificar(ruta, len(contenido), hashlib.sha256(contenido).hexdigest())
        return
    with NamedTemporaryFile(dir=ruta.parent) as temporal:
        temporal.write(contenido)
        temporal.flush()
        ruta.hardlink_to(temporal.name)


def procesar(directorio, idioma, descargar):
    origen = obtener(directorio, idioma, descargar)
    with origen.open(encoding="utf-8") as archivo:
        palabras, perfil = preparar(archivo)
    datos = ("\n".join(palabras) + "\n").encode("utf-8")
    ruta = directorio / f"{idioma}.txt"
    if hashlib.sha256(datos).hexdigest() != NORMALIZADOS[idioma][1]:
        raise ValueError("Normalización diferente de la referencia. Comprueba la versión de Unicode.")
    guardar(ruta, datos)
    perfil.update(idioma=idioma, origen=url(idioma), revision=REVISION, licencia=LICENCIA,
                  sha256_original=FUENTES[idioma][1], sha256=huella(ruta),
                  bytes=len(datos), unicode=unicodedata.unidata_version)
    return perfil


def ejecutar(directorio, descargar=False):
    destino = externo(directorio)
    destino.mkdir(parents=True, exist_ok=True)
    credito = (
        "FrequencyWords · Hermit Dave · OpenSubtitles 2018 (OPUS)\n"
        f"https://github.com/hermitdave/FrequencyWords/tree/{REVISION}\n"
        f"Contenido y listas adaptadas bajo CC BY-SA 4.0 · {LICENCIA}\n"
        "Cambios: casefold, NFC, filtro de letras latinas y longitud, suma de frecuencias, "
        "orden por frecuencia y eliminación de la columna de conteos.\n"
    )
    guardar(destino / "ATRIBUCION.txt", credito.encode("utf-8"))
    perfiles = {}
    for idioma in FUENTES:
        perfil = procesar(destino, idioma, descargar)
        perfiles[idioma] = perfil
        print(idioma, perfil["distintas"], perfil["sha256"], flush=True)
    guardar(destino / "manifest.json", (json.dumps(perfiles, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directorio", type=Path)
    parser.add_argument("--descargar", action="store_true", help="Descargar solo los originales ausentes")
    args = parser.parse_args()
    try:
        ejecutar(args.directorio, args.descargar)
    except (ValueError, OSError) as error:
        parser.error(str(error))
