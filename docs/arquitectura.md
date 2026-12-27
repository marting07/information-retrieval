# Arquitectura y contrato de búsqueda

El [motor Rust](../src/lib.rs) solo utiliza la biblioteca estándar. El
[ejecutable](../src/main.rs) carga un diccionario UTF-8 y procesa las consultas
de la entrada estándar. El [cliente Python](../laboratorio/buscar.py) inicia
un proceso por lote, sin intérprete de comandos. Una solicitud individual es
un lote de una consulta.

## Explorador visual

El [generador de Python](../laboratorio/visualizar.py) compila el ejemplo
[recorrido](../examples/recorrido.rs) con Cargo en modo desconectado. El
ejemplo registra las búsquedas del motor mediante un observador opcional.
Una [traza](../src/trace.rs) contiene el nodo, la acción, el identificador
de línea, la distancia o cota, el radio vigente y los vecinos ordenados de
cada paso. El ejemplo limita el diccionario a doce entradas porque conserva
una copia de los vecinos por paso. La búsqueda habitual omite esas copias.

Antes de exportar, Rust contrasta los recorridos exactos y el de permutantes
con presupuesto completo con el barrido. Para permutantes registra una traza
completa por consulta, modo y número de referencias. Cada prefijo de B
verificaciones se comprueba contra una consulta independiente con presupuesto
B. El visor corta la traza en ese paso y compara sus identificadores con
los del barrido. Python inserta los datos en una [plantilla](../laboratorio/visor.html)
con SVG y JavaScript para reproducir la secuencia en el navegador. El HTML
funciona sin servidor ni recursos externos. El conjunto de consultas es fijo
y el archivo contiene las palabras completas de los ejemplos sintéticos.

La vista de [resultados medidos](fase3b5/README.md) usa otra [plantilla](../laboratorio/resultados.html).
Un [lector](../laboratorio/resultados.py) toma los valores de las tablas Markdown publicadas y añade las
condiciones de cada medición. No ejecuta el motor.

## Entrada

```sh
printf 'casa\nsol\n' | ./target/debug/proximidad radio 1 ejemplos/palabras.txt
printf 'casa\n' | ./target/debug/proximidad knn 2 ejemplos/palabras.txt
```

El radio es un entero no negativo. Se exige k positivo. Ambos deben caber
en un entero sin signo del tamaño de la plataforma. El archivo y el flujo
usan una línea por registro con LF o CRLF. Se acepta la última línea sin
terminador. Una línea en blanco representa la cadena vacía. Un archivo de
cero bytes representa cero registros. Cada aparición conserva su identificador.
El texto de consulta viaja por la entrada estándar para evitar exponerlo en
los argumentos. Mantén los textos y resultados reales en ubicaciones privadas.

## Salida CSV de radio y k-NN

| Campo | Significado |
| --- | --- |
| `query_id` | Número de línea de la consulta, desde 1. |
| `rank` | Posición desde 1, ordenada por distancia y después por línea. El valor 0 indica que no hubo vecinos. |
| `item_id` | Número de línea del diccionario, desde 1. |
| `word` | Texto original del vecino. Se escapan comillas y delimitadores en CSV. |
| `distance` | Distancia entera de Levenshtein, menor es mejor. |
| `elapsed_ns` | Nanosegundos de búsqueda por consulta, sin transporte ni presentación. |
| `evaluations` | Evaluaciones de distancia de la consulta. Con `--filtrado` excluye las palabras descartadas por longitud. Una distancia abandonada al superar su límite cuenta. |
| `load_ns` | Nanosegundos de lectura y preparación del diccionario por proceso. |

La fila de rango cero deja vacíos `item_id`, `word` y `distance`. Una palabra vacía
que sí coincide tiene rango positivo e identificador. Las medidas repetidas se
cuentan una sola vez por consulta y la carga una vez por proceso. Sin consultas
solo se emite la cabecera.

Los errores de parámetros producen código 2. Los de entrada o salida producen
código 1. Rust escribe diagnósticos en stderr. Si el proceso falla a mitad del lote,
se descarta toda la salida. Python valida la cabecera, el orden de las consultas,
los rangos, las medidas repetidas y el total de respuestas. El cliente conserva
el lote completo en memoria. Para grandes volúmenes usar lotes acotados.

## Índice opcional de la fase 2a

La opción `--bkt` antes de `radio` o `knn` construye un [árbol BK](fase2a/README.md)
después de cargar el diccionario. Este se mantiene inmutable mientras exista
el índice. La carga y construcción se realizan una sola vez por proceso.
En Python se activa con `buscar(..., bkt=True)`. Sin seleccionar ningún índice el formato
de la fase 1 permanece intacto.

| Campo adicional | Alcance | Significado |
| --- | --- | --- |
| `build_ns` | Lote | Tiempo de construcción en nanosegundos, excluida la lectura del diccionario. |
| `build_evaluations` | Lote | Distancias calculadas durante la inserción. |
| `nodes` | Lote | Número de cadenas distintas. |
| `index_bytes` | Lote | Capacidad reservada para nodos, aristas, identificadores y la copia contigua de las palabras. Excluye diccionario, asignador y memoria temporal. |
| `pruned_branches` | Consulta | Subárboles excluidos por su cota, contados una sola vez. |

Las columnas se añaden en este orden incluso para una consulta sin resultados.
El campo `evaluations` cuenta pivotes visitados. Los nodos descartados son
`nodes - evaluations`. Los identificadores duplicados comparten el cálculo de
su pivote. El cliente recoge las cinco medidas en `Respuesta.bkt`, que vale
`None` para una búsqueda exhaustiva.

## Índice opcional de la fase 2b

Usa `--fqt B` antes de `radio` o `knn` o llama a `buscar(..., fqt=B)` desde Python.
La [capacidad](fase2b/README.md) B es un entero positivo y cuenta cadenas
distintas por hoja. Elige un solo índice por proceso. Se conserva el árbol
para todo el lote. La caché de distancias se reinicia en cada consulta.

El CSV del FQT conserva las ocho columnas del barrido. Añade en orden las
siguientes columnas, disponibles como `Respuesta.fqt` en el cliente.

| Campo adicional | Alcance | Significado |
| --- | --- | --- |
| `build_ns` | Lote | Tiempo de agrupación y construcción, en nanosegundos. |
| `build_evaluations` | Lote | Distancias calculadas al particionar. |
| `nodes` | Lote | Nodos internos y hojas del FQT. |
| `index_bytes` | Lote | Capacidad de vectores persistentes. Excluye diccionario, asignador y temporales. |
| `levels` | Lote | Número de niveles con pivote. Puede valer cero. |
| `pruned_branches` | Consulta | Subárboles descartados por su cota. |
| `pivot_evaluations` | Consulta | Distancias nuevas a pivotes, una por nivel alcanzado. |
| `pivot_reuses` | Consulta | Nodos internos que reutilizaron una distancia del nivel. |
| `leaf_evaluations` | Consulta | Distancias nuevas a grupos en hojas visitadas. |
| `leaf_reuses` | Consulta | Grupos de hojas que recuperaron la distancia de su pivote en caché. |

En el FQT, `evaluations = pivot_evaluations + leaf_evaluations`.
Los reusos no suman cálculos de distancia. Una misma medición se repite en
cada fila de resultado de la consulta. También se conserva en la fila de
rango cero cuando no hay vecinos.

## Índice opcional de la fase 2c

Usa `--fhfqt H` o `buscar(..., fhfqt=H)`. La [altura](fase2c/README.md)
es un entero no negativo. Con U cadenas distintas y U > 0 se exige H ≤ U.
Una altura fuera de ese intervalo produce código 2 en el ejecutable. Con
un diccionario vacío se devuelven cero nodos y niveles. Las opciones
de índice son mutuamente excluyentes.

El constructor Rust `FqTree::fixed_height` comparte con el FQT la agrupación,
el recorrido, las trazas y las columnas CSV. Para U > 0, `levels = H` y
`build_evaluations = U × H`. En ambas variantes el lector usa `Respuesta.fqt`.
Su propiedad `candidatos_hoja` suma `leaf_evaluations` y `leaf_reuses`.
Cada cadena distinta en una hoja visitada cuenta una vez, aunque tenga
varios identificadores o quede fuera de la respuesta. Los pivotes consultados
cuya hoja se descarte quedan fuera de este conteo.

## Índice opcional de la fase 2d

Usa `--fqa H` o `buscar(..., fqa=H)`. La [altura](fase2d/README.md) sigue las reglas de la
fase 2c. El CSV conserva las ocho columnas del barrido y añade las siguientes
en orden, disponibles en `Respuesta.fqa`.

| Campo adicional | Alcance | Significado |
| --- | --- | --- |
| `build_ns` | Lote | Tiempo de construcción en nanosegundos. |
| `build_evaluations` | Lote | N × H distancias entre líneas y pivotes. |
| `index_bytes` | Lote | Capacidad de los vectores persistentes, con la copia de las palabras. |
| `levels` | Lote | Número de pivotes. Vale cero en un diccionario vacío. |
| `candidates` | Consulta | Líneas cuya distancia real se calculó. |

Se cumple `evaluations = levels + candidates`.

## Índice opcional de la fase 3

Usa `--permutantes P B` o `buscar(..., permutantes=(P, B))`. Se requieren
dos enteros positivos. P es el número de referencias y B el máximo de líneas
que se verifican. En un diccionario no vacío P debe caber en el conjunto
de cadenas distintas y no pasar de 256. El ejecutable devuelve código 2 si los parámetros
son inválidos. En el diccionario vacío se construye un índice sin referencias.
Una búsqueda por radio puede omitir coincidencias y k vecinos puede devolver
menos de k líneas cuando el presupuesto o el diccionario son pequeños.

El CSV conserva las ocho columnas del barrido y añade las siguientes en
orden. El cliente las lee en `Respuesta.permutantes`. Se repiten en todas
las filas de una consulta, incluso en una respuesta vacía.

| Campo | Alcance | Significado |
| --- | --- | --- |
| `build_ns` | Lote | Tiempo de construcción en nanosegundos. |
| `build_evaluations` | Lote | N × P evaluaciones de Levenshtein. |
| `index_bytes` | Lote | Capacidad de los vectores de posiciones, identificadores de referencia y correspondencias. |
| `permutants` | Lote | Referencias seleccionadas. |
| `rank_comparisons` | Consulta | Filas comparadas por suma de desplazamientos, siempre N. |
| `candidates` | Consulta | Registros verificados, mínimo entre B y N. |
| `candidate_reuses` | Consulta | Candidatos cuya distancia se recuperó de las referencias. |

`evaluations = permutants + candidates − candidate_reuses`. La columna
`distance` contiene Levenshtein. La suma de desplazamientos se usa solo para
seleccionar candidatos y se muestra en el [explorador](fase3/README.md).
La latencia incluye ordenar las referencias, puntuar la matriz, seleccionar
candidatos y ordenarlos por distancia real. El cálculo del recall se hace
aparte, con los identificadores del barrido.

## Índice invertido de permutantes

Usa `--invertido M K B` o `buscar(..., invertido=(M, K, B))`. M es el número de referencias, K cuántas
guarda cada palabra y B el máximo de líneas que se verifican. Se exige K ≤ M, K ≤ 255 y al menos M cadenas
distintas. La respuesta puede omitir vecinos y con B ≥ N es exacta. El cliente lee las columnas en `Respuesta.invertido`.

| Campo | Alcance | Significado |
| --- | --- | --- |
| `build_ns` | Lote | Tiempo de construcción en nanosegundos. |
| `build_evaluations` | Lote | N × M evaluaciones de Levenshtein. |
| `index_bytes` | Lote | Capacidad de las listas, las referencias y la copia del texto. |
| `references` | Lote | Referencias seleccionadas. |
| `visited` | Consulta | Entradas recorridas en las K listas. |
| `candidates` | Consulta | Líneas verificadas, mínimo entre B y N. |

Se cumple `evaluations = references + candidates`.

## Búsqueda en documentos de las fases 4a y 4b

`proximidad documentos (tfidf | bm25) K DOCUMENTOS` lee un documento por línea y una consulta por línea de la
entrada estándar. Una consulta sin resultados produce una fila con `rank` 0 y sin documento.

`proximidad parecidos K DOCUMENTOS` lee un número de línea por consulta y produce los mismos campos. El documento de consulta
no aparece ni cuenta en `matched`. Una línea inexistente termina con código 2.

| Campo | Alcance | Significado |
| --- | --- | --- |
| `query_id`, `rank` | Fila | Consulta y posición, desde uno. |
| `doc_id`, `score` | Fila | Línea del documento y puntaje. Mayor es mejor. |
| `elapsed_ns` | Consulta | Tiempo de búsqueda en nanosegundos. |
| `visited` | Consulta | Entradas recorridas en las listas. |
| `matched` | Consulta | Documentos con algún término de la consulta. |
| `build_ns` | Lote | Tiempo de construcción en nanosegundos. |
| `index_bytes` | Lote | Capacidad de los vectores y texto de los términos, sin la tabla de dispersión. |
| `documents`, `terms`, `postings` | Lote | Documentos, términos distintos y entradas. |

## Parejas de la fase 4c

`proximidad copias W UMBRAL DOCUMENTOS` compara todas las parejas del archivo, sin leer la entrada estándar. Si ninguna
llega al umbral produce una fila con ambos documentos en 0.

| Campo | Alcance | Significado |
| --- | --- | --- |
| `first_id`, `second_id` | Fila | Líneas de la pareja, la menor primero. |
| `jaccard` | Fila | Secuencias comunes entre secuencias distintas de ambos. |
| `copy` | Fila | 1 si tienen las mismas palabras en el mismo orden. |
| `elapsed_ns`, `build_ns` | Lote | Tiempo de comparación y de construcción en nanosegundos. |
| `visited`, `candidates` | Lote | Entradas recorridas y parejas con alguna secuencia en común. |
| `index_bytes` | Lote | Capacidad de los vectores. |
| `documents`, `shingles`, `postings` | Lote | Documentos, secuencias distintas y entradas. |

## Vectores de la fase 5

`proximidad vectores (barrido | kdtree) (terminos | dispersion) D K DOCUMENTOS` lee un número de línea por consulta. Un documento
sin vector produce una fila con `rank` 0. Una línea inexistente termina con código 2.

| Campo | Alcance | Significado |
| --- | --- | --- |
| `query_id`, `rank`, `doc_id` | Fila | Consulta, posición y línea del vecino, desde uno. |
| `distance` | Fila | Distancia euclídea entre vectores unitarios. |
| `elapsed_ns`, `evaluations` | Consulta | Tiempo de búsqueda en nanosegundos y distancias calculadas. |
| `build_ns` | Lote | Tiempo de construcción del árbol, sin reducir los documentos. |
| `index_bytes` | Lote | Capacidad de los vectores y del árbol. |
| `documents`, `vectors`, `nodes` | Lote | Documentos, documentos con vector y nodos del árbol. |

## Parejas de la fase 6

`proximidad minhash W UMBRAL BANDAS FILAS DOCUMENTOS` produce las columnas de la [fase 4c](#parejas-de-la-fase-4c), salvo `visited`,
`shingles` y `postings`. Aquí `candidates` cuenta las parejas propuestas y verificadas, y `build_ns` incluye calcular las firmas. La firma admite
hasta 4096 valores.

## Grafos de la fase 7

`proximidad grafos CANDIDATOS GRADOS K PRESUPUESTOS DOCUMENTOS` lee una consulta de texto por línea. `GRADOS` y `PRESUPUESTOS` admiten
varios enteros separados por comas. Construye un grafo HSP y uno k-NN por grado, y repite las consultas con cada presupuesto.
`proximidad nsw ENLACES VISITAS (orden | azar) K PRESUPUESTOS DOCUMENTOS` produce las mismas columnas para cada combinación de
`ENLACES` y `VISITAS`. En ese caso `graph` es `nsw-ENLACES-VISITAS`, `neighbors_ns` es 0 y `graph_ns` es toda la construcción.

| Campo | Alcance | Significado |
| --- | --- | --- |
| `graph`, `budget` | Fila | `hsp` o `knn-GRADO`, y máximo de cosenos por consulta. |
| `query_id`, `rank`, `doc_id`, `score` | Fila | Como en la fase 4a. El puntaje es el coseno. |
| `elapsed_ns`, `evaluations` | Consulta | Tiempo de búsqueda en nanosegundos y cosenos calculados. |
| `graph_ns`, `links` | Grafo | Tiempo de elegir los enlaces y total de enlaces, contando ambos sentidos. |
| `index_bytes` | Grafo | Capacidad de los vectores y enlaces, sin la lista de candidatos ni el índice invertido. |
| `neighbors_ns`, `documents` | Lote | Tiempo de buscar los candidatos, con todos los procesadores, y documentos. |

## Compatibilidad con la fase 0

`proximidad demo ID [ID ...]` y `python3 -m laboratorio.demo` conservan su
[contrato sintético original](https://github.com/marting07/information-retrieval/blob/f667a43da6aa2529bfb59b37d4dcd74bef4dad51/docs/arquitectura.md).
Los tiempos de esa demostración siempre son cero.
