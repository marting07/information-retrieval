# Fase 4a · Buscar documentos por términos

¿Qué documentos responden mejor a unas palabras? Hasta la fase 3 se comparaban palabras completas letra por letra.
Aquí cada documento es una bolsa de términos y se ordena por **relevancia**, no por distancia.

[Motor](../../src/documents.rs) · [Pruebas](../../tests/documents.rs) · [Resultados](resultados.md)

## Ejemplo resuelto

Los cinco [documentos de ejemplo](../../ejemplos/documentos.txt) tienen 8, 8, 9, 9 y 11 términos, 9 en promedio.

```sh
printf 'espacios métricos\n' | ./target/debug/proximidad documentos bm25 3 ejemplos/documentos.txt
```

El índice invertido guarda, por término, qué documentos lo contienen y cuántas veces. La consulta solo recorre dos listas.

| Término | Lista (documento × veces) | Documentos | idf de BM25 |
| --- | --- | ---: | ---: |
| espacios | 1 × 1, 3 × 3, 4 × 1 | 3 | ln(1 + 2,5 / 3,5) = 0,539 |
| metricos | 1 × 1, 4 × 1 | 2 | ln(1 + 3,5 / 2,5) = 0,875 |

| Documento | espacios | metricos | Puntaje |
| ---: | ---: | ---: | ---: |
| 1 | 0,539 × 1,048 | 0,875 × 1,048 | **1,482** |
| 4 | 0,539 × 1 | 0,875 × 1 | 1,414 |
| 3 | 0,539 × 1,571 | | 0,847 |

El documento 3 repite «espacios» tres veces, pero eso solo multiplica su peso por 1,571. El 1 le gana al 4 porque es más corto.

## Modelos

Sean N los documentos, df los que contienen el término, tf sus apariciones en el documento, L la longitud y M la longitud media.

- **TF-IDF.** Cada término pesa (1 + ln tf) · ln(N / df), en el documento y en la consulta. El puntaje es el coseno entre ambos vectores.
- **BM25.** Suma idf · tf · (k₁ + 1) / (tf + k₁ · (1 − b + b · L / M)), con idf = ln(1 + (N − df + 0,5) / (df + 0,5)),
  k₁ = 1,2 y b = 0,75. Un término repetido en la consulta cuenta cada vez.

Un término es una secuencia de letras y cifras en minúscula. Se quitan los acentos y se conserva la ñ. No se eliminan palabras
comunes ni se reducen a su raíz, así que «permite» y «permiten» son distintos.

```text
para cada documento, contar sus términos y añadirlo a la lista de cada uno
calcular la norma TF-IDF de cada documento

para cada término distinto de la consulta que esté en el índice
    recorrer su lista y sumar su aportación a cada documento
entre los documentos con puntaje positivo, conservar los k mejores
    a igual puntaje gana la línea menor
```

Construir cuesta tiempo proporcional al texto, más ordenar los términos de cada documento. Una consulta cuesta O(N + E + C·k), con E entradas recorridas y C
documentos coincidentes en el peor caso. El índice ocupa una entrada de 8 bytes por cada par de término y documento.

## Resultados

Cada colección trae sus respuestas correctas. **nDCG@10** premia que aparezcan arriba y vale 1 si el orden es ideal.
**Recall@10** es la parte de las respuestas correctas que aparece entre los diez primeros.

| Colección | Documentos | Consultas | nDCG@10 TF-IDF | nDCG@10 BM25 | Recall@10 BM25 | p50 BM25 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SciFact, inglés | 5 183 | 300 | 0,631 | **0,663** | 0,788 | 0,060 |
| SQuAD, inglés | 20 958 | 10 570 | 0,735 | **0,802** | 0,901 | 0,122 |
| XQuAD, español | 240 | 1 190 | 0,944 | **0,949** | 0,987 | 0,017 |
| XQuAD, inglés | 240 | 1 190 | 0,955 | **0,959** | 0,992 | 0,016 |
| MessIRve, español | 160 364 | 8 099 | 0,312 | **0,350** | 0,502 | 0,620 |

- **Las búsquedas reales son mucho más difíciles.** MessIRve usa búsquedas hechas desde México. BM25 pone la respuesta entre
  los diez primeros en la mitad de los casos, frente a 99 % en XQuAD. Allí solo hay
  240 párrafos y las preguntas se escribieron viéndolos.
- **BM25 ordena mejor en las cinco colecciones.** En nDCG@10 la ventaja es mayor en SQuAD y casi nula en XQuAD.
- **El resultado se parece al publicado.** [BEIR](https://arxiv.org/pdf/2104.08663) da 0,665 para BM25 en la misma partición de SciFact, con otro programa y otros parámetros.
- **Español e inglés quedan cerca.** XQuAD tiene los mismos párrafos y preguntas en ambos idiomas. BM25 obtiene 0,949 y 0,959.
- **El índice toca demasiados documentos.** Entre 78 y 98 % comparten algún término con la consulta, casi siempre
  palabras como «the» o «de». Descartarlos sin calcular su puntaje es una mejora posible.

## Cómo se midió

| Colección | Qué se busca | Licencia |
| --- | --- | --- |
| [SciFact](https://github.com/allenai/scifact) | Los resúmenes que cita una afirmación científica | CC BY 4.0 y ODC-By 1.0 |
| [SQuAD 1.1](https://rajpurkar.github.io/SQuAD-explorer/) | El párrafo del que salió una pregunta | CC BY-SA 4.0 |
| [XQuAD](https://github.com/google-deepmind/xquad) | Igual que SQuAD, con traducción profesional | CC BY-SA 4.0 |
| [MessIRve](https://huggingface.co/datasets/spanish-ir/messirve) | El párrafo de Wikipedia que Google destacó para una búsqueda | CC BY-NC 4.0 |

De MessIRve se usan las búsquedas de prueba de México y los párrafos de todos los países. Leerla requiere pyarrow, aquí 27.0.0.
El resto solo necesita la biblioteca estándar y `--sin-messirve` la omite.

El programa descarga las copias, comprueba tamaño y SHA-256 y las guarda fuera del repositorio. Los parámetros son los
habituales y no se ajustaron con estas consultas.

Los tiempos de las fases 4 a 7 son la mediana de tres rondas en un Apple M2 Pro conectado a la corriente, con macOS 26.5.2, Rust 1.100.1 y
Python 3.11.4. Se midió el [código](https://github.com/marting07/information-retrieval/commit/1cb0ae2181ee0b762edf074cf69c406dcde30ec6) con las mediciones
en distinto orden en cada ronda. Los resultados que no son tiempos fueron idénticos en las tres y en una corrida anterior en un servidor. Entre rondas los tiempos
cambian de 5 a 11 % en el caso típico y hasta 50 % en alguna celda, porque hubo tareas de fondo del sistema. Las
[tablas de cada ronda](https://github.com/marting07/information-retrieval/tree/058e6e8bb947bcaa1d38b4223309232f4be07a7b) incluyen el registro de esas tareas.

```sh
python3 -m pip install pyarrow==27.0.0
cargo build --release --locked --offline
python3 -B -m laboratorio.documentos ./target/release/proximidad ../colecciones results/documentos.md --descargar
```

Las [pruebas de Rust](../../tests/documents.rs) recalculan ambos modelos documento por documento, sin índice. Las de
[Python](../../tests/test_integration.py) repiten BM25 y comprueban las medidas de calidad.

## Límites

- Las preguntas de SQuAD y XQuAD se escribieron viendo el párrafo, así que comparten más palabras con él que una búsqueda
  real. Además, solo se cuenta como correcto ese párrafo.
- En MessIRve solo se incluyen párrafos que responden alguna búsqueda, sin el título del artículo. El
  [estudio original](https://arxiv.org/pdf/2409.05994) busca entre 14 millones de párrafos y obtiene 0,167 con BM25, así que
  las cifras no se comparan. Cada búsqueda de México tiene un solo párrafo correcto.
- Los tiempos solo sirven para comparar modelos dentro de esta tabla.

## Lecturas

- Manning, Raghavan y Schütze, [Introduction to Information Retrieval](https://nlp.stanford.edu/IR-book/), capítulos 6 y 11.
