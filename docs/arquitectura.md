# Arquitectura y contrato de búsqueda

El [motor Rust](../src/lib.rs) solo utiliza la biblioteca estándar. El
[ejecutable](../src/main.rs) carga un diccionario UTF-8 y procesa las consultas
de la entrada estándar. El [cliente Python](../laboratorio/buscar.py) inicia
un proceso por lote, sin intérprete de comandos. Una solicitud individual es
un lote de una consulta.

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
En Python se activa con `buscar(..., bkt=True)`. Sin esta opción el formato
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

## Compatibilidad con la fase 0

`proximidad demo ID [ID ...]` y `python3 -m laboratorio.demo` conservan su
[contrato sintético original](https://github.com/marting07/information-retrieval/blob/f667a43da6aa2529bfb59b37d4dcd74bef4dad51/docs/arquitectura.md).
Los tiempos de esa demostración siempre son cero.
