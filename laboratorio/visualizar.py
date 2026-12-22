"""Genera un visor portátil con recorridos reales sobre los ejemplos del repositorio."""

import argparse
import json
import subprocess
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
EJEMPLOS = [
    ("Pivotes compartidos", "fqt.txt", ["ab", "ba", "zz"]),
    ("Palabras", "palabras.txt", ["casa", "caso", "sol"]),
    ("Vocabulario", "animales.txt", ["gato", "gasto", "lata"]),
]


def generar(motor: Path, destino: Path) -> None:
    ejemplos = []
    for nombre, archivo, adicionales in EJEMPLOS:
        ruta = RAIZ / "ejemplos" / archivo
        palabras = ruta.read_text(encoding="utf-8").splitlines()
        consultas = list(dict.fromkeys(adicionales + palabras))
        proceso = subprocess.run(
            [str(motor.resolve()), str(ruta)], check=True, text=True, encoding="utf-8",
            input="\n".join(consultas) + "\n", stdout=subprocess.PIPE,
        )
        metodos = {}
        for linea in proceso.stdout.splitlines():
            metodo, clave, datos = linea.split("\t")
            metodos.setdefault(metodo, {}).setdefault(clave, []).append(json.loads(datos))
        ejemplos.append(dict(nombre=nombre, palabras=palabras, consultas=consultas, metodos=metodos))
    plantilla = Path(__file__).with_name("visor.html").read_text(encoding="utf-8")
    datos = json.dumps(ejemplos, separators=(",", ":")).replace("<", r"\u003c")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(plantilla.replace("__RECORRIDOS__", datos), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=RAIZ / "results" / "visor.html")
    parser.add_argument("--abrir", action="store_true", help="Abrir el resultado en el navegador")
    args = parser.parse_args()
    subprocess.run(["cargo", "build", "--locked", "--offline", "--example", "recorrido"], cwd=RAIZ, check=True)
    generar(RAIZ / "target/debug/examples/recorrido", args.salida)
    print(args.salida.resolve())
    if args.abrir:
        webbrowser.open(args.salida.resolve().as_uri())


if __name__ == "__main__":
    main()
