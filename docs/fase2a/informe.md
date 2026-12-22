# Árbol BK frente al recorrido exhaustivo

Coincidencia exacta en las 2400 comparaciones medidas. Cada fila resume 120 consultas por método, sin calentamiento. Tiempos en milisegundos.

![Poda y latencia por consulta](comparacion.svg)

## Consultas de la fase 1

El recorrido exhaustivo calcula N distancias. Las columnas de distancias y ramas del BKT son medias por consulta. La poda indica qué porcentaje de nodos se evitó.

| N | Consulta | Distancias BKT | Ramas podadas | Poda | Exhaustivo p50 / p95 | BKT p50 / p95 |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| 256 | Radio 0 | 4.4 | 9.8 | 98.27% | 0.0163 / 0.0206 | 0.0005 / 0.0009 |
| 256 | Radio 1 | 127.7 | 33.1 | 50.11% | 0.0187 / 0.0192 | 0.0136 / 0.0170 |
| 256 | Radio 2 | 203.6 | 10.0 | 20.48% | 0.0190 / 0.0205 | 0.0201 / 0.0231 |
| 256 | 5-NN | 237.0 | 0.2 | 7.44% | 0.0201 / 0.0210 | 0.0252 / 0.0260 |
| 1024 | Radio 0 | 4.6 | 13.7 | 99.55% | 0.0645 / 0.0684 | 0.0006 / 0.0012 |
| 1024 | Radio 1 | 431.8 | 124.8 | 57.83% | 0.0684 / 0.0717 | 0.0475 / 0.0576 |
| 1024 | Radio 2 | 795.5 | 40.0 | 22.32% | 0.0685 / 0.0698 | 0.0765 / 0.0853 |
| 1024 | 5-NN | 911.2 | 0.6 | 11.01% | 0.0699 / 0.0735 | 0.0876 / 0.0955 |
| 4096 | Radio 0 | 4.8 | 15.6 | 99.88% | 0.2586 / 0.2662 | 0.0006 / 0.0012 |
| 4096 | Radio 1 | 1362.8 | 473.6 | 66.73% | 0.2596 / 0.2679 | 0.1457 / 0.1761 |
| 4096 | Radio 2 | 3055.5 | 230.8 | 25.40% | 0.2595 / 0.2690 | 0.3035 / 0.3403 |
| 4096 | 5-NN | 3503.5 | 1.2 | 14.47% | 0.2630 / 0.2756 | 0.3460 / 0.3798 |
| 16384 | Radio 0 | 5.0 | 19.2 | 99.97% | 1.0209 / 1.0453 | 0.0005 / 0.0012 |
| 16384 | Radio 1 | 3996.3 | 1748.2 | 75.61% | 1.0235 / 1.0833 | 0.4235 / 0.5250 |
| 16384 | Radio 2 | 11386.9 | 1346.2 | 30.50% | 1.0203 / 1.0446 | 1.1540 / 1.2984 |
| 16384 | 5-NN | 13611.6 | 2.5 | 16.92% | 1.0666 / 1.1043 | 1.3656 / 1.5031 |

## Control con palabras posteriores a las primeras 24

| N | Consulta | Distancias BKT | Ramas podadas | Poda | Exhaustivo p50 / p95 | BKT p50 / p95 |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| 16384 | Radio 0 | 11.4 | 32.9 | 99.93% | 1.0489 / 1.0918 | 0.0013 / 0.0019 |
| 16384 | Radio 1 | 4697.3 | 2006.3 | 71.33% | 1.0394 / 1.0829 | 0.5054 / 0.5838 |
| 16384 | Radio 2 | 13938.4 | 1593.8 | 14.93% | 1.0338 / 1.0817 | 1.2843 / 1.3520 |
| 16384 | 5-NN | 16383.0 | 1.0 | 0.01% | 1.0575 / 1.1000 | 1.5060 / 1.7224 |

## Construcción

Mediana de cuatro construcciones por tamaño en la serie de referencia. El espacio reservado por los vectores excluye las palabras del diccionario.

| N | Nodos | Distancias de construcción | Construcción (ms) | Índice (KiB) |
| ---: | ---: | ---: | ---: | ---: |
| 256 | 256 | 1486 | 0.1138 | 22.7 |
| 1024 | 1024 | 7504 | 0.5755 | 89.2 |
| 4096 | 4096 | 35758 | 2.7732 | 356.2 |
| 16384 | 16384 | 164321 | 13.2699 | 1416.1 |

Máximo de memoria residente entre los procesos del motor · 4.36 MiB.
