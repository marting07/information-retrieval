# Búsqueda exhaustiva en palabras sintéticas

Semilla 1729. Cada fila resume 120 observaciones en milisegundos.
Cada consulta evaluó exactamente tantas distancias como palabras había.

| Palabras | Consulta | Carga (ms) | Mediana (ms) | p95 (ms) |
| ---: | :--- | ---: | ---: | ---: |
| 256 | Radio 1 | 0.1159 | 0.0163 | 0.0165 |
| 256 | 5-NN | 0.0599 | 0.0172 | 0.0177 |
| 1024 | Radio 1 | 0.1367 | 0.0648 | 0.0664 |
| 1024 | 5-NN | 0.1564 | 0.0664 | 0.0676 |
| 4096 | Radio 1 | 0.4109 | 0.2596 | 0.2995 |
| 4096 | 5-NN | 0.4558 | 0.2668 | 0.2702 |
| 16384 | Radio 1 | 1.5030 | 1.0602 | 1.0991 |
| 16384 | 5-NN | 1.5204 | 1.0659 | 1.1060 |

Máximo de memoria residente de los procesos del motor · 2.86 MiB.

![Latencias medianas por tamaño y modo](latencia.svg)
