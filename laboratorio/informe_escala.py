"""Resume bloques completos sin exportar textos ni identificadores de consulta."""

import csv
import json
import math
from pathlib import Path
from collections import defaultdict
from statistics import mean, median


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
        medidas = [fila for b in bloques for fila in b["medidas"]]
        ref, bkt, dist, ramas = zip(*medidas, strict=True)
        t0, p0, q0 = latencia(ref)
        t1, p1, q1 = latencia(bkt)
        costo = mean(b["construccion_ns"] for b in bloques)
        ahorro = mean(ref) - mean(bkt)
        yield dict(
            n=n, idioma=idioma, modo=modo, valor=valor,
            semillas=len(bloques) * plan.bloque // plan.consultas, observaciones=len(ref),
            barrido_p50_ms=t0, barrido_p95_ms=p0, bkt_p50_ms=t1, bkt_p95_ms=p1,
            razon_p50=round(median(ref)/median(bkt), 3) if median(bkt) else None,
            barrido_qps=q0, bkt_qps=q1, distancias=round(mean(dist), 2),
            evitadas_pct=round(100 * (1 - mean(dist)/n), 2), ramas=round(mean(ramas), 2),
            construir_ms=round(costo/1e6, 3),
            construir_distancias=round(mean(b["construccion_distancias"] for b in bloques), 2),
            indice_mib=round(mean(b["indice_bytes"] for b in bloques)/2**20, 3),
            amortizacion=math.ceil(costo/ahorro) if ahorro > 0 else None,
        )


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
        "Las latencias están en ms. La razón divide la mediana del barrido entre la del BKT. "
        "Valores superiores a 1 favorecen al árbol. El ahorro mide distancias evitadas.", "",
    ]
    if rss:
        lineas.extend([f"Máximo residente observado en procesos del motor hasta el último bloque "
                       f"confirmado de cada ejecución · {rss / 2**20:.2f} MiB.", ""])
    lineas.extend([
        "| N | Idioma | Consulta | Semillas | Barrido p50 | p95 | BKT p50 | p95 | Razón | Ahorro |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    with (destino / "resumen.csv").open("w", encoding="utf-8", newline="") as f:
        if filas:
            escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
            escritor.writeheader()
            escritor.writerows(filas)
    for r in filas:
        lineas.append(
            "| {n} | {idioma} | {modo} {valor} | {semillas} | {barrido_p50_ms} | {barrido_p95_ms} | "
            "{bkt_p50_ms} | {bkt_p95_ms} | {razon_p50} | {evitadas_pct} % |".format(**r))
    if not filas:
        lineas.extend(["", "Aún no hay series completas."])
    (destino / "informe.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    plantilla = Path(__file__).with_name("escala.html").read_text(encoding="utf-8")
    contenido = json.dumps(dict(data=filas, profile=perfil, count=len(registros), total=total,
                                queries=plan.consultas, reps=plan.repeticiones)).replace("<", r"\u003c")
    (destino / "escala.html").write_text(plantilla.replace("/*RESULTADOS*/", contenido), encoding="utf-8")
