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

Antes de exportar, Rust comprueba el resultado de cada recorrido contra
el barrido. Python inserta los datos en una [plantilla](../laboratorio/visor.html)
con SVG y JavaScript para reproducir la secuencia en el navegador. El HTML
funciona sin servidor ni recursos externos. El conjunto de consultas es fijo
y el archivo contiene las palabras completas de los ejemplos sintéticos.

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
| `evaluations` | Evaluaciones de distancia de la consulta. |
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
| `index_bytes` | Lote | Capacidad reservada para nodos, aristas e identificadores duplicados. Excluye diccionario, asignador y memoria temporal. |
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
un diccionario vacío se devuelven cero nodos y niveles. Las tres opciones
de índice son mutuamente excluyentes.

El constructor Rust `FqTree::fixed_height` comparte con el FQT la agrupación,
el recorrido, las trazas y las columnas CSV. Para U > 0, `levels = H` y
`build_evaluations = U × H`. En ambas variantes el lector usa `Respuesta.fqt`.
Su propiedad `candidatos_hoja` suma `leaf_evaluations` y `leaf_reuses`.
Cada cadena distinta en una hoja visitada cuenta una vez, aunque tenga
varios identificadores o quede fuera de la respuesta. Los pivotes consultados
cuya hoja se descarte quedan fuera de este conteo.

## Compatibilidad con la fase 0

`proximidad demo ID [ID ...]` y `python3 -m laboratorio.demo` conservan su
[contrato sintético original](https://github.com/marting07/information-retrieval/blob/f667a43da6aa2529bfb59b37d4dcd74bef4dad51/docs/arquitectura.md).
Los tiempos de esa demostración siempre son cero.
