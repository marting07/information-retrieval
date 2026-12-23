# Primera comparación sobre vocabularios de subtítulos

Un millón de formas distintas por idioma. El árbol BK devolvió la misma lista ordenada que el barrido en las 288 consultas medidas y en el calentamiento.

Cada fila resume 72 observaciones tras el calentamiento. Los tiempos están en ms. La razón divide las medianas del barrido y el BKT. Distancias es la media del BKT. El ahorro de distancias se calcula frente a un millón por consulta.

| Idioma | Consulta | Barrido p50 | p95 | BKT p50 | p95 | Razón | Distancias | Ahorro |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Español | Radio 1 | 93.667 | 125.716 | 7.069 | 12.100 | 13.25× | 14624.7 | 98.54 % |
| Español | 5 vecinos | 91.814 | 121.853 | 52.487 | 179.391 | 1.75× | 122182.2 | 87.78 % |
| Inglés | Radio 1 | 76.450 | 114.671 | 9.020 | 16.837 | 8.48× | 20038.6 | 98.00 % |
| Inglés | 5 vecinos | 76.686 | 107.341 | 93.599 | 165.309 | 0.82× | 164956.1 | 83.50 % |

## Construcción y amortización

Una construcción por fila. Los MiB solo incluyen los vectores persistentes del árbol. El umbral estima cuántas consultas del mismo tipo recuperan la construcción a partir del ahorro medio por consulta. El guion indica que el ahorro medio fue nulo o negativo.

| Idioma | Consulta | Distancias al construir | ms | MiB | Ahorro medio en ms | Umbral |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Español | Radio 1 | 9426276 | 2273.53 | 87.73 | 90.150 | 26 |
| Español | 5 vecinos | 9426276 | 2077.40 | 87.73 | 27.933 | 75 |
| Inglés | Radio 1 | 9813276 | 1885.71 | 88.09 | 72.175 | 27 |
| Inglés | 5 vecinos | 9813276 | 2077.10 | 88.09 | -7.908 | — |

Máxima memoria residente entre procesos del motor · 167.38 MiB.

## Desglose por tipo de entrada

Cada fila contiene 36 observaciones. Distancias y ramas descartadas son medias del BKT.

| Idioma | Consulta | Entrada | Barrido p50 | p95 | BKT p50 | p95 | Distancias | Ramas |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Español | Radio 1 | Presente | 81.627 | 125.716 | 7.475 | 13.206 | 16271.6 | 17446.5 |
| Español | Radio 1 | Omisión | 102.280 | 126.375 | 7.069 | 10.054 | 12977.8 | 13651.5 |
| Español | 5 vecinos | Presente | 80.582 | 121.903 | 18.662 | 116.835 | 68750.3 | 38226.8 |
| Español | 5 vecinos | Omisión | 100.966 | 121.853 | 95.356 | 189.312 | 175614.2 | 77666.6 |
| Inglés | Radio 1 | Presente | 76.121 | 107.254 | 8.313 | 15.555 | 18049.8 | 18081.7 |
| Inglés | Radio 1 | Omisión | 81.365 | 116.451 | 10.437 | 17.539 | 22027.3 | 21649.5 |
| Inglés | 5 vecinos | Presente | 72.008 | 106.657 | 86.483 | 228.016 | 154896.7 | 66924.9 |
| Inglés | 5 vecinos | Omisión | 81.738 | 116.241 | 107.161 | 160.557 | 175015.5 | 77026.4 |

[Fuentes, preparación y límites](README.md) · [Generador](../../laboratorio/experimento_corpus.py)
