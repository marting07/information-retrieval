# Fase 7 · Buscar saltando entre documentos parecidos

¿Se puede llegar a los documentos más parecidos sin recorrer listas de términos? Un grafo une cada documento con otros cercanos, y la
búsqueda salta de uno a otro. Con 160 064 párrafos, el grafo **HSP** encuentra 93 % de los vecinos en 0,40 ms, frente a 1,18 ms de la
búsqueda exacta. A cambio, construirlo tarda 24 segundos con 12 hilos.

[Motor](../../src/graph.rs) · [Pruebas](../../tests/graph.rs) · [Medición](../../laboratorio/grafos.py) · [Resultados](resultados.md)

Esta página compara k-NN y HSP. El [grafo NSW](nsw.md) se construye sin calcular antes los vecinos exactos.

## Dos formas de elegir los enlaces

- **k-NN.** Cada documento se une con sus k más parecidos.
- **HSP**, prueba de medio espacio. Se une con el más parecido y descarta los que están más cerca de ese vecino que de él. Repite con los que
  quedan. Así no gasta enlaces en vecinos que ya se alcanzan pasando por otro, y no hay que elegir k.

**Ejemplo.** En los [documentos de ejemplo](../../ejemplos/documentos.txt), el 3 tiene tres vecinos posibles.

| Vecino del 3 | Coseno con el 3 | Decisión de HSP |
| ---: | ---: | --- |
| 1 | 0,042 | Se enlaza, es el más parecido |
| 5 | 0,041 | Se enlaza, porque su coseno con el 1 es 0 |
| 4 | 0,037 | Se descarta, porque su coseno con el 1 es 0,150 |

Desde el 3 se llega al 4 pasando por el 1.

En ambos grafos los enlaces valen en los dos sentidos. HSP se calcula sobre los 64 vecinos exactos de cada documento, no sobre toda la colección. La
mayoría de los párrafos casi no se parece entre sí, y sin ese límite habría que revisar cerca de 160 mil candidatos por documento.

## Cómo se busca

```sh
printf 'espacios métricos\n' | ./target/debug/proximidad grafos 3 2 3 4,5 ejemplos/documentos.txt
```

```text
calcular el coseno de 32 documentos repartidos por la colección
mientras quede presupuesto
    tomar el documento más parecido que aún no se haya expandido
    calcular el coseno de sus vecinos no visitados
    si ya no queda ninguno por expandir, entrar por otro documento
devolver los k mejores que se visitaron
```

El presupuesto es el número de cosenos. Si alcanza para toda la colección, la respuesta es exacta.

## Resultados

MessIRve, 160 064 párrafos y 300 párrafos apartados como consulta, que no están en el grafo. La búsqueda exacta tarda 1,18 ms.

| Documentos visitados | HSP | 16-NN | 32-NN | 4-NN | HSP ms |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 500 | **60,9 %** | 50,1 % | 44,0 % | 42,8 % | 0,126 |
| 1 000 | **81,1 %** | 75,6 % | 73,4 % | 62,9 % | 0,201 |
| 2 000 | **92,7 %** | 87,6 % | 87,0 % | 77,8 % | 0,397 |
| 4 000 | **96,6 %** | 95,0 % | 94,9 % | 86,3 % | 0,700 |
| 8 000 | **98,3 %** | 97,0 % | 97,7 % | 90,6 % | 1,385 |

- **HSP gana en todos los presupuestos.** Tiene 23,4 enlaces por documento, casi los mismos que 16-NN con 24,1, pero mejor repartidos. También ocupa menos que 32-NN.
- **Más enlaces no siempre ayudan.** Con pocas visitas, 32-NN gasta el presupuesto en documentos muy parecidos entre sí.
- **El grafo gana a la búsqueda exacta si se acepta perder algo.** Con 97 % tarda 0,70 ms. Para 98 % ya conviene la exacta.
- **En colecciones chicas compensa menos.** En SQuAD, con 20 658 párrafos, 97 % toma 0,13 ms y la búsqueda exacta 0,23. Para 99 % ya tardan casi lo mismo.
- **Construir es lo caro.** Buscar los 64 vecinos exactos tomó 24 segundos con 12 hilos. Elegir los enlaces HSP, medio más. El índice invertido se construye en unos 2 segundos.

## Cómo se midió

Usa SQuAD y MessIRve, descritas en la [fase 4a](../fase4a/README.md#cómo-se-midió), con semilla 1729. Los tiempos son la [mediana de tres rondas](../fase4a/README.md#cómo-se-midió)
en un Apple M2 Pro. Tarda menos de un minuto. Las consultas usan un solo hilo.

```sh
python3 -m pip install pyarrow==27.0.0
cargo build --release --locked --offline
python3 -B -m laboratorio.grafos ./target/release/proximidad ../colecciones results/grafos.md --descargar
```

## Límites

- Las consultas son párrafos completos. Una búsqueda de pocas palabras no se parece a casi ningún documento y el grafo no tendría hacia dónde avanzar. No se midió.
- Los tiempos cambian entre rondas, hasta 38 % en la misma búsqueda. El recall por visitas no cambia.
- 300 consultas y una sola elección de las entradas. No se probaron más de 64 candidatos para HSP.
- La búsqueda exacta también se puede acelerar, por ejemplo empezando por los términos más raros. Esa comparación está pendiente.

## Lecturas

- Chávez, Dobrev, Kranakis, Opatrny, Stacho, Tejeda y Urrutia, [Half-Space Proximal](https://www.matem.unam.mx/~urrutia/online_papers/opidis05.pdf), donde se define la prueba.
- Talamantes y Chávez, [Instance-based learning using the Half-Space Proximal Graph](https://arxiv.org/abs/2102.02755).
- Malkov, Ponomarenko, Logvinov y Krylov, [grafos navegables de mundo pequeño](https://doi.org/10.1016/j.is.2013.10.006).
