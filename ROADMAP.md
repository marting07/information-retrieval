# Ruta de estudio

El [programa C28 de la UMSNH](https://www.fismat.umich.mx/PlanEstudiosReglamentos/Programas%20Computo%20PDF/C28RecuperacionDeInformacion.pdf#page=1)
orienta el modelado, la evaluación y la indexación. El programa consultado no
identifica al docente. Esta secuencia es una adaptación propia que incorpora
artículos de Edgar Chávez y sus colaboradores.

**Estado actual.** Las fases [0](https://github.com/marting07/information-retrieval/pull/1),
[1](https://github.com/marting07/information-retrieval/pull/2),
[2a](https://github.com/marting07/information-retrieval/pull/3),
[2b](https://github.com/marting07/information-retrieval/pull/4),
[2c](https://github.com/marting07/information-retrieval/pull/5),
[3](https://github.com/marting07/information-retrieval/pull/6) y
[3b.1](https://github.com/marting07/information-retrieval/pull/7) ya se integraron
en la rama principal. El [explorador](README.md#explorador-visual) permite
comparar los permutantes con los índices exactos. La [fase 3b.2](docs/fase3b2/README.md)
estudia siete tamaños con resultados incrementales. Hay un [piloto completo](docs/fase3b2/piloto.md)
y un [estudio completo](docs/fase3b2/resultados.md) de cinco semillas. Los tiempos
del BKT están lastrados por la [disposición de sus datos en memoria](docs/fase3b2/README.md#por-qué-ganaba-el-barrido).
El árbol ya se compacta y la [fase 3b.3](docs/fase3b3/README.md) repitió la matriz. La
[fase 4a](docs/fase4a/README.md) inicia la búsqueda en documentos y la
[fase 4b](docs/fase4b/README.md) encuentra documentos parecidos a otro.
La [fase 4c](docs/fase4c/README.md) detecta copias y ediciones. La
[fase 5](docs/fase5/README.md) mide hasta dónde sirve un kd-tree
y la [fase 6](docs/fase6/README.md) compara MinHash y LSH con la búsqueda exacta de copias.
La [fase 7](docs/fase7/README.md) busca con grafos k-NN, HSP y [NSW](docs/fase7/nsw.md).

## Palabras

| Fase | Pregunta | Entrega y comprobación |
| --- | --- | --- |
| 0 | ¿Se puede probar el motor sin Python? | Compilación sin dependencias, contrato CSV, pruebas separadas, integración y [controles del repositorio](docs/seguridad.md). |
| 1 | ¿Qué significa estar cerca? | Axiomas métricos, Levenshtein, radio y k-NN exhaustivos. Resolver ejemplos a mano y fijar el tratamiento de Unicode, empates y duplicados. |
| 2a | ¿Qué ramas permite descartar la desigualdad triangular? | BKT con aristas de distancia entera. Variar el radio y verificar los resultados frente a la fase 1. |
| 2b | ¿Cuánto ahorra compartir un pivote por nivel? | FQT. Contar las evaluaciones reutilizadas y comparar con BKT. |
| 2c | ¿Cómo cambia el costo al fijar la altura? | FHFQT, también llamado FHQT. Variar la profundidad y medir candidatos, memoria y latencia. |
| 2d | ¿Se puede recorrer el mismo árbol sin guardar sus nodos? | [FQA](docs/fase2d/README.md). Ordenar las distancias a los pivotes y comparar con BKT, FHFQT y barrido filtrado. |
| 3 | ¿Cuánta calidad se pierde al examinar menos candidatos? | Ordenar permutantes, comparar las permutaciones y recalcular las distancias originales de los candidatos. Graficar recall@k frente al costo. |

Para la fase 1, un diccionario de prueba puede contener `casa`, `casas`, `cosa`
y `perro`. Al consultar `casa` con radio 1 se esperan las tres primeras palabras.
Las dos últimas de ese conjunto empatan a una edición. Una prueba de los dos
vecinos más cercanos necesita una regla explícita para resolver ese empate.

Lecturas de referencia para las fases 1 a 3:

- Chávez, Navarro, Baeza-Yates y Marroquín, [Searching in Metric Spaces](https://dsl.cds.iisc.ac.in/~course/TIDS/papers/metric.pdf).
- Chávez, Marroquín y Navarro, [Overcoming the Curse of Dimensionality](https://users.dcc.uchile.cl/~gnavarro/ps/cbmi99.pdf).
- Chávez, Figueroa y Navarro, [Effective Proximity Retrieval by Ordering Permutations](https://pubmed.ncbi.nlm.nih.gov/18617721/).

## Fase 3b · Evaluación a escala con palabras reales

¿Cuánto trabajo ahorra un índice y cuándo se traduce ese ahorro en una respuesta
más rápida? Mediremos por idioma, sin mezclar resultados de distintos tamaños.

| Fase | Experimento | Evidencia para avanzar |
| --- | --- | --- |
| [3b.1](docs/fase3b1/README.md) | Preparar vocabularios reales en español e inglés y probar barrido y BKT. | Reproducir huellas y perfiles. Comparar resultados ordenados por radio y k-NN para palabras presentes y omisiones. |
| [3b.2](docs/fase3b2/README.md) | Tomar muestras anidadas de 10, 25, 50, 100, 250 y 500 mil y un millón por idioma. Guardar y reanudar bloques verificados. Llegar a diez millones solo con fuentes suficientes y memoria disponible. | Sin inflar las listas con duplicados. Fijar consultas comunes, separar ajuste y evaluación, variar semillas y registrar límites de recursos. |
| [3b.3](docs/fase3b3/README.md) | Comparar barrido, barrido filtrado, BKT y FQA en la matriz de 3b.2. Medir [permutantes](docs/fase3b3/permutantes.md) y [FQT](docs/fase3b3/fqt.md) aparte. | Exigir igualdad para métodos exactos y medir recall@k para aproximados. Registrar construcción, memoria, distancias, p50, p95 y consultas por segundo. |
| [3b.4](docs/fase3b4/README.md) | Muestrear pares y estudiar la distribución de distancias. | Comparar histogramas y estimaciones de dimensión intrínseca por idioma y longitud con la poda observada. |
| [3b.5](docs/fase3b5/README.md) | Incorporar resultados de palabras y documentos al explorador visual. | Filtrar por idioma o colección, tamaño, índice y consulta. Mostrar costo, calidad, variabilidad y procedencia de los agregados. |
| [3b.6](docs/fase3b6/README.md) | Estimar cuándo se amortiza cada índice. | Repetir desde una copia limpia y justificar cuándo elegir barrido, búsqueda exacta indexada o aproximación según memoria, latencia y cobertura. |

## Documentos

| Fase | Consulta o experimento | Verificación |
| --- | --- | --- |
| [4a](docs/fase4a/README.md) | Recuperar documentos para los términos «espacios métricos» con índice invertido, TF-IDF y BM25. | Recalcular las puntuaciones de cada modelo sin índice. Evaluar relevancia con juicios independientes. |
| [4b](docs/fase4b/README.md) | Buscar artículos similares a uno dado con vectores TF-IDF y coseno. | Excluir el documento de consulta por identificador, definir el caso de vector nulo y comparar con todos los demás. |
| [4c](docs/fase4c/README.md) | Detectar copias exactas y versiones editadas con secuencias de palabras y Jaccard. | Distinguir una copia, una edición y un texto diferente sobre el mismo tema. Medir omisiones y falsos positivos. |
| [5](docs/fase5/README.md) | Construir un kd-tree para distintas dimensiones. | Normalizar tras elegir coordenadas. Comparar con la búsqueda euclídea exhaustiva sobre los mismos vectores y medir la poda. |
| [6](docs/fase6/README.md) | Generar pares candidatos con MinHash y LSH por bandas. | Verificar con Jaccard exacto y medir pares recuperados frente a todas las parejas sobre el mismo umbral. |
| [7a](docs/fase7/README.md) | Comparar grafos k-NN y HSP. | Separar el costo de construcción de la calidad de búsqueda. Variar el presupuesto de nodos visitados. |
| [7b](docs/fase7/nsw.md) | Construir un grafo NSW: insertar los documentos uno por uno y enlazar cada uno con los vecinos que encuentra una búsqueda en el grafo ya construido. | Compararlo con k-NN y HSP en las mismas consultas y presupuestos. Medir la construcción y variar los enlaces y el orden de inserción. |

Lecturas para las fases 4 a 7:

- Manning, Raghavan y Schütze, [Introduction to Information Retrieval](https://nlp.stanford.edu/IR-book/).
- Princeton, [ejercicio de árboles kd](https://coursera.cs.princeton.edu/algs4/assignments/kdtree/specification.php).
- Stanford, [MinHash y LSH](https://web.stanford.edu/class/cs246/slides/03-lsh.pdf).
- Talamantes y Chávez, [grafos de proximidad por semiespacios](https://arxiv.org/abs/2102.02755).
- Malkov, Ponomarenko, Logvinov y Krylov, [grafos navegables de mundo pequeño (NSW)](https://doi.org/10.1016/j.is.2013.10.006).

Cada entrega algorítmica sigue el [protocolo de experimentación](docs/experimentos.md).
