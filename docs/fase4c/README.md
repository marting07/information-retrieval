# Fase 4c · Copias y versiones editadas

¿Qué documentos son copias o ediciones de otro? La [fase 4b](../fase4b/README.md) compara de qué palabras habla cada texto.
Aquí importa que las palabras aparezcan **seguidas**, porque dos textos distintos sobre un tema comparten palabras, pero pocas frases.

[Motor](../../src/shingles.rs) · [Pruebas](../../tests/shingles.rs) · [Medición](../../laboratorio/copias.py) · [Resultados](resultados.md)

## Ejemplo resuelto

```sh
./target/debug/proximidad copias 3 0.2 ejemplos/copias.txt
```

Compara todas las parejas del archivo con secuencias de W = 3 palabras y muestra las que llegan al umbral 0,2.
Las tres primeras líneas tienen 6 secuencias cada una.

| Pareja | Secuencias en común | Secuencias distintas entre ambas | Jaccard | Copia |
| --- | ---: | ---: | ---: | --- |
| 1 y 2 | 6 | 6 | 6 / 6 = **1** | Sí, solo cambian mayúsculas, acentos y punto |
| 1 y 3 | 3 | 9 | 3 / 9 = **0,333** | No |

La línea 3 solo cambia «guarda» por «conserva», pero esa palabra estaba en 3 de las 6 secuencias. En un texto largo, el mismo cambio casi no se nota.

## Cómo funciona

```text
para cada documento, reunir sus secuencias distintas de W palabras
    si tiene menos de W palabras, usar el texto completo como única secuencia
guardar en qué documentos aparece cada secuencia
para cada documento, recorrer las listas de sus secuencias
    contar cuántas comparte con cada documento posterior
    Jaccard = comunes / (secuencias de uno + secuencias del otro − comunes)
```

- Solo se comparan parejas que comparten alguna secuencia. Las demás tienen Jaccard 0, así que no se pierde ninguna.
- **Copia** significa las mismas palabras en el mismo orden. Un Jaccard de 1 no basta: «a b a b» y «a b a b a b a b» tienen las mismas secuencias de dos palabras.
- Un documento vacío no forma parejas.

## Resultados

Se tomaron 1 000 párrafos reales de cada colección y se agregaron versiones con palabras quitadas, sustituidas o añadidas al azar.
La tabla da la parte de cada versión que se detecta en MessIRve, entre 166 364 documentos.

| W | Umbral | Copia | 5 % alterado | 10 % | 20 % | 40 % | Oraciones reordenadas | Comparar todo |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 0,3 | 100 % | 100 % | 100 % | 88,1 % | 1,2 % | 100 % | 4,04 s |
| 3 | 0,5 | 100 % | 99,8 % | 88,4 % | 13,0 % | 0 % | 100 % | 4,04 s |
| **5** | **0,3** | 100 % | 99,9 % | 90,6 % | 17,6 % | 0 % | 100 % | **0,10 s** |
| 5 | 0,5 | 100 % | 88,9 % | 33,2 % | 0,9 % | 0 % | 100 % | 0,10 s |
| 8 | 0,3 | 100 % | 92,6 % | 47,7 % | 1,5 % | 0 % | 100 % | 0,04 s |

- **W = 5 con umbral 0,3 es un buen punto de partida.** Encuentra 9 de cada 10 textos con 10 % de palabras alteradas y compara
  todo en 0,10 s, después de 4,2 s de construcción. Para ediciones mayores conviene W = 3, que tarda 40 veces más en comparar.
- **El mismo tema casi no confunde.** En SQuAD, 23 de 549 837 parejas del mismo artículo pasan de 0,3 con W = 5. Entre
  artículos distintos hay 20, y algunas son ediciones reales, como la misma noticia en los artículos de dos músicos.
- **Las plantillas sí confunden.** En MessIRve hay 4 018 parejas de artículos distintos sobre ese umbral. Al revisar una muestra
  aparecen textos hechos con el mismo molde, como los de cada distrito electoral, municipio o dominio de internet. Se
  parecen al escribirse, pero no son versiones uno del otro. Jaccard no puede separarlos por sí solo.

## Cómo se midió

Usa SQuAD y MessIRve, descritas en la [fase 4a](../fase4a/README.md#cómo-se-midió), con semilla 1729. Los tiempos son la [mediana de tres rondas](../fase4a/README.md#cómo-se-midió)
en un Apple M2 Pro. Los párrafos alterados tienen al menos 40 palabras y dos oraciones. Las pruebas comparan los conjuntos de todas las parejas, sin índice.

```sh
python3 -m pip install pyarrow==27.0.0
cargo build --release --locked --offline
python3 -B -m laboratorio.copias ./target/release/proximidad ../colecciones results/copias.md --descargar
```

## Límites

- Las ediciones son artificiales. Una persona cambia frases completas y no palabras al azar, así que las cifras reales pueden ser otras.
- Las parejas originales sobre el umbral no están clasificadas una por una. Son una cota de las falsas alarmas, no su número.
- Los textos cortos son más sensibles, como muestra el ejemplo.
- La comparación es exacta y crece con las secuencias repetidas. Con W = 3 ya hay 327 millones de parejas candidatas. La fase 6 probará MinHash y LSH contra esta referencia.
