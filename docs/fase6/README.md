# Fase 6 · Copias con MinHash y LSH

¿Se pueden encontrar las copias y ediciones sin contar todas las secuencias que comparten los textos? Sí. Con 64 bandas de 2 filas se
recuperan 4 098 de 4 099 parejas en 2,5 segundos, frente a 3,8 de la [búsqueda exacta](../fase4c/README.md), contando la construcción.

[Motor](../../src/minhash.rs) · [Pruebas](../../tests/minhash.rs) · [Medición](../../laboratorio/minhash.py) · [Resultados](resultados.md)

## Cómo funciona

**MinHash.** Una función asigna un número a cada secuencia de palabras y cada documento guarda solo el menor. La probabilidad de que dos documentos
tengan el mismo mínimo es su Jaccard, porque el menor de la unión tiene que estar en ambos. Con muchas funciones se obtiene
una **firma** de tamaño fijo, sin importar el largo del texto.

**LSH por bandas.** La firma se divide en B bandas de F filas. Dos documentos se comparan solo si coinciden en todas las filas de
alguna banda. Para eso basta ordenar los documentos por cada banda y mirar los que quedan iguales.

```text
para cada documento, calcular los B × F mínimos de sus secuencias
para cada banda
    ordenar los documentos por los valores de la banda
    proponer las parejas con valores iguales
para cada pareja propuesta, sin repetir
    calcular el Jaccard exacto y conservarla si llega al umbral
```

Como cada propuesta se verifica, **ninguna pareja devuelta es falsa, pero puede faltar alguna**.

## Ejemplo resuelto

La probabilidad de proponer una pareja con Jaccard J es 1 − (1 − Jᶠ)ᴮ. En los [textos de ejemplo](../../ejemplos/copias.txt), las líneas 1 y 3
tienen Jaccard 1/3 con secuencias de tres palabras.

| Bandas × filas | Coincidir en una banda | Proponer la pareja 1 y 3 |
| --- | ---: | ---: |
| 16 × 2 | (1/3)² = 0,111 | 1 − 0,889¹⁶ = **85 %** |
| 4 × 4 | (1/3)⁴ = 0,012 | 1 − 0,988⁴ = **5 %** |

Las líneas 1 y 2 son copias, tienen la misma firma y siempre se proponen.

```sh
./target/debug/proximidad minhash 3 0.2 16 2 ejemplos/copias.txt
```

## Resultados

MessIRve, 160 364 párrafos en español. Cada celda da la parte recuperada y, entre paréntesis, la que predice la fórmula.

| W | Bandas × filas | Jaccard ≥ 0,3 | Jaccard ≥ 0,5 | Parejas verificadas | Total s | MiB |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 5 | Exacto | 100 % | 100 % | 3 828 931 | 3,79 | 225 |
| 5 | 32 × 4 | 73,2 % (64,1 %) | 98,0 % (97,6 %) | 3 739 | 2,33 | 131 |
| 5 | 40 × 3 | 93,8 % (90,8 %) | 100 % (99,9 %) | 7 541 | 2,32 | 126 |
| **5** | **64 × 2** | **100 %** (100 %) | 100 % (100 %) | 46 177 | **2,52** | 131 |
| 3 | Exacto | 100 % | 100 % | 305 132 095 | 7,51 | 161 |
| 3 | 40 × 3 | 88,2 % (90,4 %) | 100 % (99,9 %) | 27 799 | 2,29 | 126 |
| 3 | 64 × 2 | 100 % (100 %) | 100 % (100 %) | 1 598 009 | 5,95 | 131 |

- **La ganancia está en construir, no en comparar.** Con W = 5 el índice exacto compara en 0,09 s y LSH en 0,44. Pero el exacto tarda 3,70 s en construirse y las
  firmas 2,08. Si el índice exacto ya existe, no hace falta LSH.
- **Las bandas deciden qué se pierde.** Más filas proponen menos parejas y pierden las menos parecidas. Con umbral 0,5 basta 40 × 3. Con 0,3 conviene 64 × 2.
- **Con secuencias cortas ayuda más.** Con W = 3 hay 305 millones de parejas que comparten algo. LSH verifica 28 mil y termina en un tercio del tiempo, si se
  acepta perder 12 % de las parejas desde 0,3.
- **La fórmula acierta, pero no exactamente.** Muchas parejas vienen de textos con la misma plantilla y tienen firmas parecidas, así que ganan o se pierden juntas.

## Cómo se midió

Usa MessIRve, descrita en la [fase 4a](../fase4a/README.md#cómo-se-midió), sin versiones alteradas. Las funciones son fijas, así que las parejas se repiten en cada
corrida. Los tiempos son la [mediana de tres rondas](../fase4a/README.md#cómo-se-midió) en un Apple M2 Pro, por columna. El total incluye separar las palabras. La medición
se detiene si LSH devuelve una pareja que no está en la respuesta exacta.

```sh
python3 -m pip install pyarrow==27.0.0
cargo build --release --locked --offline
python3 -B -m laboratorio.minhash ./target/release/proximidad ../colecciones results/minhash.md --descargar
```

## Límites

- Solo se probó hasta 160 364 documentos. Con W = 5 la ventaja sube de 1,15 a 1,5 veces entre 40 mil y 160 mil, como muestra la tabla de [crecimiento](resultados.md#crecimiento). Con tamaños mayores no se midió.
- Un solo juego de funciones de dispersión. Con otro cambiarían algunas de las parejas perdidas.
- El índice exacto podría construirse más rápido, por ejemplo con números en lugar de secuencias completas como claves.

## Lecturas

- Andrei Broder, «On the resemblance and containment of documents», 1997. Propone comparar textos con mínimos.
- Stanford, [MinHash y LSH](https://web.stanford.edu/class/cs246/slides/03-lsh.pdf).
