# Arquitectura y contrato de la fase 0

El ejecutable de [Rust](../src/main.rs) se compila solo con la biblioteca
estándar. En etapas posteriores calculará las distancias, construirá los
índices y resolverá las consultas. El [cliente de Python](../laboratorio/demo.py)
ejecuta el binario sin intérprete de comandos y lee el flujo de salida en UTF-8.
Las visualizaciones y el análisis experimental podrán usar paquetes de Python.

## Intercambio sintético

1. El cliente pasa `demo` y uno o varios identificadores sintéticos como argumentos.
2. Rust comprueba el lote completo antes de emitir la cabecera y dos filas por
   identificador. Mantiene el orden de entrada, incluidos los identificadores repetidos.
3. Python comprueba la cabecera y convierte cada fila a un registro tipado.
   Un proceso fallido se comunica como error y no produce resultados parciales.

| Campo | Significado |
| --- | --- |
| `query_id` | Identificador UTF-8 de la consulta. Admite comas, comillas y saltos de línea con escape CSV. |
| `rank` | Posición desde 1 dentro de la consulta. |
| `item_id` | Identificador del resultado sintético. |
| `distance` | Distancia de ejemplo, 0 o 1. |
| `elapsed_ns` | Nanosegundos de búsqueda por consulta. En la demostración vale 0. |
| `evaluations` | Número de evaluaciones de distancia por consulta. En la demostración vale 0. |

Las dos mediciones pertenecen a la consulta. Se repiten en cada fila y se
contabilizan una sola vez. El programa escribe diagnósticos en el flujo de
error. Termina con código 2 si faltan identificadores, alguno está vacío o
solo contiene espacios. Un error de escritura produce el código 1.

## Límites y siguiente paso

Este contrato prueba transporte y conserva el orden. La demostración no carga
un corpus ni cronometra consultas. Usa solo identificadores sintéticos porque
los argumentos pueden ser visibles en la lista de procesos.

Antes de incorporar consultas reales, definir la entrada de texto por flujo o
archivo, la representación de consultas sin resultados y la distinción entre
distancias y puntuaciones de relevancia. Medir cada búsqueda dentro de Rust
con el índice ya cargado. Medir por separado arranque, transporte y presentación.
