"""Resume bloques completos sin exportar textos ni identificadores de consulta."""

import csv
import json
import math
from pathlib import Path
from collections import defaultdict
from statistics import mean, median

from laboratorio.escala import METODOS

NOMBRES = {"barrido": "Barrido", "filtrado": "Barrido filtrado", "bkt": "BKT",
           "fqa16": "FQA 16", "fqa24": "FQA 24"}


def latencia(ns):
    tiempos = sorted(ns)
    return (round(median(tiempos) / 1e6, 4),
            round(tiempos[math.ceil(0.95 * len(tiempos)) - 1] / 1e6, 4),
            round(1e9 / mean(tiempos), 2) if sum(tiempos) else None)


def resumir(plan, registros):
    grupos = defaultdict(list)
    for (n, semilla, idioma, modo, valor, inicio), dato in registros.items():
        grupos[n, idioma, modo, valor, semilla].append(dato)
    # No dar más peso a una semilla por haber completado más bloques.
    series = defaultdict(list)
    for (*clave, semilla), bloques in grupos.items():
        if len(bloques) * plan.bloque == plan.consultas:
            series[tuple(clave)].extend(bloques)
    for (n, idioma, modo, valor), bloques in sorted(series.items()):
        columnas = list(zip(*(fila for b in bloques for fila in b["medidas"]), strict=True))
        r = dict(n=n, idioma=idioma, modo=modo, valor=valor,
                 semillas=len(bloques) * plan.bloque // plan.consultas, observaciones=len(columnas[0]))
        for j, m in enumerate(METODOS):
            tiempos, distancias = columnas[2*j:2*j+2]
            r[f"{m}_p50_ms"], r[f"{m}_p95_ms"], r[f"{m}_qps"] = latencia(tiempos)
            r[f"{m}_distancias_pct"] = round(100 * mean(distancias) / n, 2)
        for m in bloques[0]["indices"]:
            costo, calculos, memoria = map(mean, zip(*(b["indices"][m] for b in bloques), strict=True))
            # La amortización se mide contra el rival sin índice más rápido.
            ahorro = min(mean(columnas[0]), mean(columnas[2])) - mean(columnas[2*list(METODOS).index(m)])
            r[f"{m}_construir_ms"] = round(costo / 1e6, 3)
            r[f"{m}_construir_distancias"] = round(calculos, 2)
            r[f"{m}_indice_mib"] = round(memoria / 2**20, 3)
            r[f"{m}_amortizacion"] = math.ceil(costo / ahorro) if ahorro > 0 else None
        yield r


def generar(destino, perfil, plan, registros):
    destino.mkdir(parents=True, exist_ok=True)
    filas = list(resumir(plan, registros))
    total = len(list(plan.tareas()))
    rss = max((b["rss_max_bytes"] or 0 for b in registros.values()), default=0)
    estado = "completo" if len(registros) == total else "parcial"
    lineas = [
        f"# Escalabilidad · perfil {perfil} · resultado {estado}", "",
        f"Bloques confirmados {len(registros)} de {total}. Cada fila incluye solo semillas con "
        f"las {plan.consultas} consultas y {plan.repeticiones} repeticiones terminadas.",
        "Cada celda da la mediana y el p95 en ms, y el porcentaje medio de distancias respecto a N. "
        "En negritas, la menor mediana de la fila.", "",
    ]
    if rss:
        lineas.extend([f"Máximo residente observado en procesos del motor hasta el último bloque "
                       f"confirmado de cada ejecución · {rss / 2**20:.2f} MiB.", ""])
    lineas.extend([
        "| N | Idioma | Consulta | Semillas | " + " | ".join(NOMBRES[m] for m in METODOS) + " |",
        "| ---: | --- | --- | ---: |" + " ---: |" * len(METODOS),
    ])
    with (destino / "resumen.csv").open("w", encoding="utf-8", newline="") as f:
        if filas:
            escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
            escritor.writeheader()
            escritor.writerows(filas)
    for r in filas:
        menor = min(r[f"{m}_p50_ms"] for m in METODOS)
        celdas = []
        for m in METODOS:
            p50 = r[f"{m}_p50_ms"]
            celdas.append(f"{f'**{p50}**' if p50 == menor else p50} / {r[f'{m}_p95_ms']} · "
                          f"{r[f'{m}_distancias_pct']} %")
        lineas.append(f"| {r['n']} | {r['idioma']} | {r['modo']} {r['valor']} | {r['semillas']} | "
                      + " | ".join(celdas) + " |")
    if not filas:
        lineas.extend(["", "Aún no hay series completas."])
    (destino / "informe.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    plantilla = Path(__file__).with_name("escala.html").read_text(encoding="utf-8")
    contenido = json.dumps(dict(data=filas, methods=NOMBRES, profile=perfil, count=len(registros), total=total,
                                queries=plan.consultas, reps=plan.repeticiones)).replace("<", r"\u003c")
    (destino / "escala.html").write_text(plantilla.replace("/*RESULTADOS*/", contenido), encoding="utf-8")
