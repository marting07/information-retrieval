# Cuándo se paga cada índice

100 consultas por idioma y semilla. Semillas 1729, 1730, 1731. El invertido usa solo la primera.

## Método exacto más barato según el número de consultas

| N | Idioma | Consulta | Menor costo total |
| ---: | --- | --- | --- |
| 10000 | es | radio 1 | Filtrado hasta 62, FQT 64 hasta 1111, FQA 24 desde 1112 |
| 10000 | es | radio 2 | Filtrado hasta 50, FQT 64 desde 51 |
| 10000 | es | radio 3 | Filtrado hasta 99, FQT 64 desde 100 |
| 10000 | es | 10 vecinos | Filtrado hasta 49, FQT 64 desde 50 |
| 100000 | es | radio 1 | Filtrado hasta 73, FQT 64 hasta 3035, FQA 24 desde 3036 |
| 100000 | es | radio 2 | Filtrado hasta 62, FQT 64 desde 63 |
| 100000 | es | radio 3 | Filtrado hasta 94, FQT 64 desde 95 |
| 100000 | es | 10 vecinos | Filtrado hasta 97, FQT 64 hasta 830, FQA 24 desde 831 |
| 1000000 | es | radio 1 | Filtrado hasta 105, FQT 64 hasta 2511, FQA 24 desde 2512 |
| 1000000 | es | radio 2 | Filtrado hasta 94, FQT 64 desde 95 |
| 1000000 | es | radio 3 | Filtrado hasta 104, FQT 64 desde 105 |
| 1000000 | es | 10 vecinos | Filtrado hasta 98, FQT 64 hasta 6910, FQA 24 desde 6911 |
| 10000 | en | radio 1 | Filtrado hasta 63, FQT 64 hasta 1564, FQA 24 desde 1565 |
| 10000 | en | radio 2 | Filtrado hasta 67, FQT 64 desde 68 |
| 10000 | en | radio 3 | Filtrado hasta 92, FQT 64 desde 93 |
| 10000 | en | 10 vecinos | Filtrado hasta 50, FQT 64 desde 51 |
| 100000 | en | radio 1 | Filtrado hasta 77, FQT 64 hasta 48713, FQA 24 desde 48714 |
| 100000 | en | radio 2 | Filtrado hasta 75, FQT 64 desde 76 |
| 100000 | en | radio 3 | Filtrado hasta 113, FQT 64 desde 114 |
| 100000 | en | 10 vecinos | Filtrado hasta 73, FQT 64 hasta 350, FQA 24 desde 351 |
| 1000000 | en | radio 1 | Filtrado hasta 104, FQT 64 desde 105 |
| 1000000 | en | radio 2 | Filtrado hasta 154, FQT 64 desde 155 |
| 1000000 | en | radio 3 | Filtrado hasta 509, FQT 64 desde 510 |
| 1000000 | en | 10 vecinos | Filtrado hasta 102, FQT 64 hasta 607, FQA 24 desde 608 |

## Costos

«Se paga en» es la primera cantidad de consultas en que construir y buscar cuesta menos que el barrido filtrado.

| N | Idioma | Consulta | Método | Recall % | Construir ms | Media ms | MiB | Se paga en |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 10000 | es | radio 1 | Filtrado | 100.0 | 0.0 | 0.123 | 0.0 | – |
| 10000 | es | radio 1 | BKT | 100.0 | 5.7 | 0.054 | 0.7 | 82 |
| 10000 | es | radio 1 | FQA 24 | 100.0 | 14.5 | 0.027 | 0.6 | 152 |
| 10000 | es | radio 1 | FQT 64 | 100.0 | 5.4 | 0.035 | 0.7 | 63 |
| 10000 | es | radio 1 | Invertido | 100.0 | 589.9 | 0.107 | 1.0 | 36931 |
| 10000 | es | radio 2 | Filtrado | 100.0 | 0.0 | 0.252 | 0.0 | – |
| 10000 | es | radio 2 | BKT | 100.0 | 5.6 | 0.238 | 0.7 | 405 |
| 10000 | es | radio 2 | FQA 24 | 100.0 | 14.5 | 0.146 | 0.6 | 136 |
| 10000 | es | radio 2 | FQT 64 | 100.0 | 5.4 | 0.145 | 0.7 | 51 |
| 10000 | es | radio 2 | Invertido | 97.3 | 589.5 | 0.115 | 1.0 | 4303 |
| 10000 | es | radio 3 | Filtrado | 100.0 | 0.0 | 0.359 | 0.0 | – |
| 10000 | es | radio 3 | BKT | 100.0 | 5.6 | 0.451 | 0.7 | – |
| 10000 | es | radio 3 | FQA 24 | 100.0 | 14.4 | 0.362 | 0.6 | – |
| 10000 | es | radio 3 | FQT 64 | 100.0 | 6.2 | 0.297 | 0.7 | 100 |
| 10000 | es | radio 3 | Invertido | 83.7 | 599.4 | 0.137 | 1.0 | 2701 |
| 10000 | es | 10 vecinos | Filtrado | 100.0 | 0.0 | 0.432 | 0.0 | – |
| 10000 | es | 10 vecinos | BKT | 100.0 | 5.7 | 0.450 | 0.7 | – |
| 10000 | es | 10 vecinos | FQA 24 | 100.0 | 14.5 | 0.384 | 0.6 | 297 |
| 10000 | es | 10 vecinos | FQT 64 | 100.0 | 5.5 | 0.322 | 0.7 | 50 |
| 10000 | es | 10 vecinos | Invertido | 94.3 | 589.9 | 0.124 | 1.0 | 1914 |
| 100000 | es | radio 1 | Filtrado | 100.0 | 0.0 | 1.339 | 0.0 | – |
| 100000 | es | radio 1 | BKT | 100.0 | 130.5 | 0.275 | 7.5 | 123 |
| 100000 | es | radio 1 | FQA 24 | 100.0 | 177.0 | 0.176 | 6.8 | 153 |
| 100000 | es | radio 1 | FQT 64 | 100.0 | 83.2 | 0.207 | 7.0 | 74 |
| 100000 | es | radio 1 | Invertido | 99.8 | 6987.7 | 0.618 | 9.9 | 9688 |
| 100000 | es | radio 2 | Filtrado | 100.0 | 0.0 | 2.467 | 0.0 | – |
| 100000 | es | radio 2 | BKT | 100.0 | 139.3 | 1.969 | 7.5 | 280 |
| 100000 | es | radio 2 | FQA 24 | 100.0 | 177.0 | 1.285 | 6.8 | 150 |
| 100000 | es | radio 2 | FQT 64 | 100.0 | 82.9 | 1.131 | 7.0 | 63 |
| 100000 | es | radio 2 | Invertido | 96.1 | 6914.2 | 0.645 | 9.9 | 3796 |
| 100000 | es | radio 3 | Filtrado | 100.0 | 0.0 | 3.431 | 0.0 | – |
| 100000 | es | radio 3 | BKT | 100.0 | 122.6 | 3.971 | 7.5 | – |
| 100000 | es | radio 3 | FQA 24 | 100.0 | 177.4 | 3.395 | 6.8 | 4878 |
| 100000 | es | radio 3 | FQT 64 | 100.0 | 83.1 | 2.549 | 7.0 | 95 |
| 100000 | es | radio 3 | Invertido | 84.6 | 7252.1 | 0.822 | 9.9 | 2780 |
| 100000 | es | 10 vecinos | Filtrado | 100.0 | 0.0 | 3.076 | 0.0 | – |
| 100000 | es | 10 vecinos | BKT | 100.0 | 144.8 | 2.767 | 7.5 | 469 |
| 100000 | es | 10 vecinos | FQA 24 | 100.0 | 176.4 | 1.972 | 6.8 | 160 |
| 100000 | es | 10 vecinos | FQT 64 | 100.0 | 98.4 | 2.066 | 7.0 | 98 |
| 100000 | es | 10 vecinos | Invertido | 97.5 | 7032.9 | 0.731 | 9.9 | 2999 |
| 1000000 | es | radio 1 | Filtrado | 100.0 | 0.0 | 17.354 | 0.0 | – |
| 1000000 | es | radio 1 | BKT | 100.0 | 3150.1 | 1.743 | 77.9 | 202 |
| 1000000 | es | radio 1 | FQA 24 | 100.0 | 2233.6 | 1.191 | 70.3 | 139 |
| 1000000 | es | radio 1 | FQT 64 | 100.0 | 1675.2 | 1.413 | 72.8 | 106 |
| 1000000 | es | radio 1 | Invertido | 99.8 | 108658.9 | 10.698 | 100.9 | 16326 |
| 1000000 | es | radio 2 | Filtrado | 100.0 | 0.0 | 28.654 | 0.0 | – |
| 1000000 | es | radio 2 | BKT | 100.0 | 3213.2 | 19.174 | 77.9 | 339 |
| 1000000 | es | radio 2 | FQA 24 | 100.0 | 3115.5 | 14.889 | 70.3 | 227 |
| 1000000 | es | radio 2 | FQT 64 | 100.0 | 1601.1 | 11.742 | 72.8 | 95 |
| 1000000 | es | radio 2 | Invertido | 97.1 | 112242.8 | 14.350 | 100.9 | 7848 |
| 1000000 | es | radio 3 | Filtrado | 100.0 | 0.0 | 40.975 | 0.0 | – |
| 1000000 | es | radio 3 | BKT | 100.0 | 3440.5 | 42.975 | 77.9 | – |
| 1000000 | es | radio 3 | FQA 24 | 100.0 | 2364.6 | 39.876 | 70.3 | 2153 |
| 1000000 | es | radio 3 | FQT 64 | 100.0 | 1690.8 | 24.773 | 72.8 | 105 |
| 1000000 | es | radio 3 | Invertido | 86.3 | 84143.5 | 13.222 | 100.9 | 3032 |
| 1000000 | es | 10 vecinos | Filtrado | 100.0 | 0.0 | 24.357 | 0.0 | – |
| 1000000 | es | 10 vecinos | BKT | 100.0 | 3202.6 | 11.723 | 77.9 | 254 |
| 1000000 | es | 10 vecinos | FQA 24 | 100.0 | 2293.6 | 7.204 | 70.3 | 134 |
| 1000000 | es | 10 vecinos | FQT 64 | 100.0 | 1674.2 | 7.293 | 72.8 | 99 |
| 1000000 | es | 10 vecinos | Invertido | 99.6 | 88187.3 | 10.941 | 100.9 | 6574 |
| 10000 | en | radio 1 | Filtrado | 100.0 | 0.0 | 0.116 | 0.0 | – |
| 10000 | en | radio 1 | BKT | 100.0 | 5.3 | 0.051 | 0.7 | 81 |
| 10000 | en | radio 1 | FQA 24 | 100.0 | 12.4 | 0.029 | 0.6 | 143 |
| 10000 | en | radio 1 | FQT 64 | 100.0 | 5.2 | 0.034 | 0.6 | 64 |
| 10000 | en | radio 1 | Invertido | 97.8 | 543.9 | 0.126 | 1.0 | – |
| 10000 | en | radio 2 | Filtrado | 100.0 | 0.0 | 0.212 | 0.0 | – |
| 10000 | en | radio 2 | BKT | 100.0 | 5.2 | 0.216 | 0.7 | – |
| 10000 | en | radio 2 | FQA 24 | 100.0 | 12.4 | 0.147 | 0.6 | 190 |
| 10000 | en | radio 2 | FQT 64 | 100.0 | 5.2 | 0.135 | 0.6 | 68 |
| 10000 | en | radio 2 | Invertido | 96.7 | 545.0 | 0.112 | 1.0 | 5439 |
| 10000 | en | radio 3 | Filtrado | 100.0 | 0.0 | 0.336 | 0.0 | – |
| 10000 | en | radio 3 | BKT | 100.0 | 5.2 | 0.411 | 0.7 | – |
| 10000 | en | radio 3 | FQA 24 | 100.0 | 12.4 | 0.345 | 0.6 | – |
| 10000 | en | radio 3 | FQT 64 | 100.0 | 5.3 | 0.279 | 0.6 | 93 |
| 10000 | en | radio 3 | Invertido | 83.7 | 544.7 | 0.121 | 1.0 | 2528 |
| 10000 | en | 10 vecinos | Filtrado | 100.0 | 0.0 | 0.434 | 0.0 | – |
| 10000 | en | 10 vecinos | BKT | 100.0 | 5.3 | 0.427 | 0.7 | 842 |
| 10000 | en | 10 vecinos | FQA 24 | 100.0 | 12.6 | 0.443 | 0.6 | – |
| 10000 | en | 10 vecinos | FQT 64 | 100.0 | 5.3 | 0.327 | 0.6 | 51 |
| 10000 | en | 10 vecinos | Invertido | 93.9 | 547.8 | 0.125 | 1.0 | 1777 |
| 100000 | en | radio 1 | Filtrado | 100.0 | 0.0 | 1.247 | 0.0 | – |
| 100000 | en | radio 1 | BKT | 100.0 | 130.2 | 0.287 | 7.3 | 136 |
| 100000 | en | radio 1 | FQA 24 | 100.0 | 165.7 | 0.217 | 6.5 | 161 |
| 100000 | en | radio 1 | FQT 64 | 100.0 | 80.0 | 0.219 | 6.8 | 78 |
| 100000 | en | radio 1 | Invertido | 99.2 | 6397.3 | 0.691 | 9.6 | 11520 |
| 100000 | en | radio 2 | Filtrado | 100.0 | 0.0 | 2.216 | 0.0 | – |
| 100000 | en | radio 2 | BKT | 100.0 | 132.1 | 1.846 | 7.3 | 358 |
| 100000 | en | radio 2 | FQA 24 | 100.0 | 148.6 | 1.393 | 6.5 | 181 |
| 100000 | en | radio 2 | FQT 64 | 100.0 | 79.4 | 1.167 | 6.8 | 76 |
| 100000 | en | radio 2 | Invertido | 97.1 | 7705.2 | 0.780 | 9.6 | 5369 |
| 100000 | en | radio 3 | Filtrado | 100.0 | 0.0 | 3.505 | 0.0 | – |
| 100000 | en | radio 3 | BKT | 100.0 | 129.9 | 3.912 | 7.3 | – |
| 100000 | en | radio 3 | FQA 24 | 100.0 | 181.5 | 3.203 | 6.5 | 602 |
| 100000 | en | radio 3 | FQT 64 | 100.0 | 81.2 | 2.791 | 6.8 | 114 |
| 100000 | en | radio 3 | Invertido | 84.0 | 6230.0 | 0.714 | 9.6 | 2233 |
| 100000 | en | 10 vecinos | Filtrado | 100.0 | 0.0 | 3.743 | 0.0 | – |
| 100000 | en | 10 vecinos | BKT | 100.0 | 134.6 | 2.781 | 7.3 | 140 |
| 100000 | en | 10 vecinos | FQA 24 | 100.0 | 157.1 | 2.393 | 6.5 | 117 |
| 100000 | en | 10 vecinos | FQT 64 | 100.0 | 84.0 | 2.602 | 6.8 | 74 |
| 100000 | en | 10 vecinos | Invertido | 97.7 | 6423.9 | 0.674 | 9.6 | 2093 |
| 1000000 | en | radio 1 | Filtrado | 100.0 | 0.0 | 16.936 | 0.0 | – |
| 1000000 | en | radio 1 | BKT | 100.0 | 3218.2 | 1.981 | 76.1 | 216 |
| 1000000 | en | radio 1 | FQA 24 | 100.0 | 2033.0 | 1.879 | 68.5 | 136 |
| 1000000 | en | radio 1 | FQT 64 | 100.0 | 1598.2 | 1.657 | 71.0 | 105 |
| 1000000 | en | radio 1 | Invertido | 100.0 | 94959.6 | 9.200 | 99.0 | 12276 |
| 1000000 | en | radio 2 | Filtrado | 100.0 | 0.0 | 26.349 | 0.0 | – |
| 1000000 | en | radio 2 | BKT | 100.0 | 3007.4 | 17.923 | 76.1 | 357 |
| 1000000 | en | radio 2 | FQA 24 | 100.0 | 2414.4 | 16.141 | 68.5 | 237 |
| 1000000 | en | radio 2 | FQT 64 | 100.0 | 1929.6 | 13.838 | 71.0 | 155 |
| 1000000 | en | radio 2 | Invertido | 96.9 | 106114.4 | 11.364 | 99.0 | 7082 |
| 1000000 | en | radio 3 | Filtrado | 100.0 | 0.0 | 39.430 | 0.0 | – |
| 1000000 | en | radio 3 | BKT | 100.0 | 3571.4 | 58.163 | 76.1 | – |
| 1000000 | en | radio 3 | FQA 24 | 100.0 | 2254.3 | 44.717 | 68.5 | – |
| 1000000 | en | radio 3 | FQT 64 | 100.0 | 1817.3 | 35.860 | 71.0 | 510 |
| 1000000 | en | radio 3 | Invertido | 85.9 | 97374.9 | 10.809 | 99.0 | 3403 |
| 1000000 | en | 10 vecinos | Filtrado | 100.0 | 0.0 | 26.588 | 0.0 | – |
| 1000000 | en | 10 vecinos | BKT | 100.0 | 3182.5 | 14.407 | 76.1 | 262 |
| 1000000 | en | 10 vecinos | FQA 24 | 100.0 | 1987.8 | 10.566 | 68.5 | 125 |
| 1000000 | en | 10 vecinos | FQT 64 | 100.0 | 1572.0 | 11.251 | 71.0 | 103 |
| 1000000 | en | 10 vecinos | Invertido | 99.6 | 94568.0 | 9.140 | 99.0 | 5420 |
