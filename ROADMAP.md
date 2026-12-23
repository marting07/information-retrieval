# Ruta de estudio

El [programa C28 de la UMSNH](https://www.fismat.umich.mx/PlanEstudiosReglamentos/Programas%20Computo%20PDF/C28RecuperacionDeInformacion.pdf#page=1)
orienta el modelado, la evaluación y la indexación. El programa consultado no
identifica al docente. Esta secuencia es una adaptación propia que incorpora
artículos de Edgar Chávez y sus colaboradores.

**Estado actual.** Las fases [0](https://github.com/marting07/information-retrieval/pull/1),
[1](https://github.com/marting07/information-retrieval/pull/2),
[2a](https://github.com/marting07/information-retrieval/pull/3),
[2b](https://github.com/marting07/information-retrieval/pull/4) y
[2c](https://github.com/marting07/information-retrieval/pull/5) ya se integraron
en la rama principal. La [fase 3](docs/fase3/README.md) estudia la búsqueda
aproximada con permutantes. El [informe](docs/fase3/informe.md) mide recall@5
frente al costo. El [explorador](README.md#explorador-visual) permite cambiar
las referencias y los candidatos y comparar el resultado con los índices
exactos. La fase 4a abordará la recuperación léxica de documentos.

## Palabras

| Fase | Pregunta | Entrega y comprobación |
| --- | --- | --- |
| 0 | ¿Se puede probar el motor sin Python? | Compilación sin dependencias, contrato CSV, pruebas separadas, integración y [controles del repositorio](docs/seguridad.md). |
| 1 | ¿Qué significa estar cerca? | Axiomas métricos, Levenshtein, radio y k-NN exhaustivos. Resolver ejemplos a mano y fijar el tratamiento de Unicode, empates y duplicados. |
| 2a | ¿Qué ramas permite descartar la desigualdad triangular? | BKT con aristas de distancia entera. Variar el radio y verificar los resultados frente a la fase 1. |
| 2b | ¿Cuánto ahorra compartir un pivote por nivel? | FQT. Contar las evaluaciones reutilizadas y comparar con BKT. |
| 2c | ¿Cómo cambia el costo al fijar la altura? | FHFQT, también llamado FHQT. Variar la profundidad y medir candidatos, memoria y latencia. |
| 3 | ¿Cuánta calidad se pierde al examinar menos candidatos? | Ordenar permutantes, comparar las permutaciones y recalcular las distancias originales de los candidatos. Graficar recall@k frente al costo. |

Para la fase 1, un diccionario de prueba puede contener `casa`, `casas`, `cosa`
y `perro`. Al consultar `casa` con radio 1 se esperan las tres primeras palabras.
Las dos últimas de ese conjunto empatan a una edición. Una prueba de los dos
vecinos más cercanos necesita una regla explícita para resolver ese empate.

Lecturas de referencia para las fases 1 a 3:

- Chávez, Navarro, Baeza-Yates y Marroquín, [Searching in Metric Spaces](https://dsl.cds.iisc.ac.in/~course/TIDS/papers/metric.pdf).
- Chávez, Marroquín y Navarro, [Overcoming the Curse of Dimensionality](https://users.dcc.uchile.cl/~gnavarro/ps/cbmi99.pdf).
- Chávez, Figueroa y Navarro, [Effective Proximity Retrieval by Ordering Permutations](https://pubmed.ncbi.nlm.nih.gov/18617721/).

## Documentos

| Fase | Consulta o experimento | Verificación |
| --- | --- | --- |
| 4a | Recuperar documentos para los términos «espacios métricos» con índice invertido, TF-IDF y BM25. | Recalcular las puntuaciones de cada modelo sin índice. Evaluar relevancia con juicios independientes. |
| 4b | Buscar artículos similares a uno dado con vectores TF-IDF y coseno. | Excluir el documento de consulta por identificador, definir el caso de vector nulo y comparar con todos los demás. |
| 4c | Detectar copias exactas y versiones editadas con secuencias de palabras y Jaccard. | Distinguir una copia, una edición y un texto diferente sobre el mismo tema. Medir omisiones y falsos positivos. |
| 5 | Construir un kd-tree para distintas dimensiones. | Normalizar tras elegir coordenadas. Comparar con la búsqueda euclídea exhaustiva sobre los mismos vectores y medir la poda. |
| 6 | Generar pares candidatos con MinHash y LSH por bandas. | Verificar con Jaccard exacto y medir pares recuperados frente a todas las parejas sobre el mismo umbral. |
| 7 | Comparar grafos k-NN y HSP. | Separar el costo de construcción de la calidad de búsqueda. Variar el presupuesto de nodos visitados. |

Lecturas para las fases 4 a 7:

- Manning, Raghavan y Schütze, [Introduction to Information Retrieval](https://nlp.stanford.edu/IR-book/).
- Princeton, [ejercicio de árboles kd](https://coursera.cs.princeton.edu/algs4/assignments/kdtree/specification.php).
- Stanford, [MinHash y LSH](https://web.stanford.edu/class/cs246/slides/03-lsh.pdf).
- Talamantes y Chávez, [grafos de proximidad por semiespacios](https://arxiv.org/abs/2102.02755).

Cada entrega algorítmica sigue el [protocolo de experimentación](docs/experimentos.md).
