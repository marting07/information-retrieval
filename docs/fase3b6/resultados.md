# Cuándo se paga cada índice

100 consultas por idioma y semilla. Semillas 1729, 1730, 1731. Los permutantes usan solo la primera.

## Método exacto más barato según el número de consultas

| N | Idioma | Consulta | Menor costo total |
| ---: | --- | --- | --- |
| 10000 | es | radio 1 | Filtrado hasta 54, FQT 64 hasta 1401, FQA 24 desde 1402 |
| 10000 | es | radio 2 | Filtrado hasta 64, FQT 64 hasta 2189, FQA 24 desde 2190 |
| 10000 | es | radio 3 | Filtrado hasta 98, FQT 64 desde 99 |
| 10000 | es | 10 vecinos | Filtrado hasta 40, FQT 64 desde 41 |
| 100000 | es | radio 1 | Filtrado hasta 70, FQT 64 hasta 4265, FQA 24 desde 4266 |
| 100000 | es | radio 2 | Filtrado hasta 66, FQT 64 desde 67 |
| 100000 | es | radio 3 | Filtrado hasta 82, FQT 64 desde 83 |
| 100000 | es | 10 vecinos | Filtrado hasta 43, FQT 64 desde 44 |
| 1000000 | es | radio 1 | Filtrado hasta 119, FQT 64 hasta 3944, FQA 24 desde 3945 |
| 1000000 | es | radio 2 | Filtrado hasta 105, FQT 64 desde 106 |
| 1000000 | es | radio 3 | Filtrado hasta 117, FQT 64 desde 118 |
| 1000000 | es | 10 vecinos | Filtrado hasta 67, FQT 64 desde 68 |
| 10000 | en | radio 1 | Filtrado hasta 54, FQT 64 hasta 2073, FQA 24 desde 2074 |
| 10000 | en | radio 2 | Filtrado hasta 60, FQT 64 desde 61 |
| 10000 | en | radio 3 | Filtrado hasta 83, FQT 64 desde 84 |
| 10000 | en | 10 vecinos | Filtrado hasta 40, FQT 64 desde 41 |
| 100000 | en | radio 1 | Filtrado hasta 63, FQT 64 hasta 5865, FQA 24 desde 5866 |
| 100000 | en | radio 2 | Filtrado hasta 62, FQT 64 desde 63 |
| 100000 | en | radio 3 | Filtrado hasta 74, FQT 64 desde 75 |
| 100000 | en | 10 vecinos | Filtrado hasta 39, FQT 64 desde 40 |
| 1000000 | en | radio 1 | Filtrado hasta 107, FQT 64 desde 108 |
| 1000000 | en | radio 2 | Filtrado hasta 100, FQT 64 desde 101 |
| 1000000 | en | radio 3 | Filtrado hasta 116, FQT 64 desde 117 |
| 1000000 | en | 10 vecinos | Filtrado hasta 64, FQT 64 desde 65 |

## Costos

«Se paga en» es la primera cantidad de consultas en que construir y buscar cuesta menos que el barrido filtrado.

| N | Idioma | Consulta | Método | Recall % | Construir ms | Media ms | MiB | Se paga en |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 10000 | es | radio 1 | Filtrado | 100.0 | 0.0 | 0.108 | 0.0 | – |
| 10000 | es | radio 1 | BKT | 100.0 | 4.7 | 0.053 | 0.7 | 85 |
| 10000 | es | radio 1 | FQA 24 | 100.0 | 12.9 | 0.029 | 0.6 | 164 |
| 10000 | es | radio 1 | FQT 64 | 100.0 | 3.9 | 0.035 | 0.7 | 55 |
| 10000 | es | radio 1 | Completo | 99.3 | 60.0 | 0.086 | 0.7 | 2756 |
| 10000 | es | radio 1 | Invertido | 100.0 | 604.5 | 0.118 | 1.0 | – |
| 10000 | es | radio 2 | Filtrado | 100.0 | 0.0 | 0.205 | 0.0 | – |
| 10000 | es | radio 2 | BKT | 100.0 | 4.6 | 0.224 | 0.7 | – |
| 10000 | es | radio 2 | FQA 24 | 100.0 | 12.9 | 0.141 | 0.6 | 201 |
| 10000 | es | radio 2 | FQT 64 | 100.0 | 3.9 | 0.145 | 0.7 | 65 |
| 10000 | es | radio 2 | Completo | 94.7 | 59.6 | 0.093 | 0.7 | 532 |
| 10000 | es | radio 2 | Invertido | 97.3 | 600.2 | 0.120 | 1.0 | 7034 |
| 10000 | es | radio 3 | Filtrado | 100.0 | 0.0 | 0.343 | 0.0 | – |
| 10000 | es | radio 3 | BKT | 100.0 | 4.6 | 0.425 | 0.7 | – |
| 10000 | es | radio 3 | FQA 24 | 100.0 | 12.9 | 0.350 | 0.6 | – |
| 10000 | es | radio 3 | FQT 64 | 100.0 | 3.9 | 0.303 | 0.7 | 99 |
| 10000 | es | radio 3 | Completo | 82.2 | 59.8 | 0.102 | 0.7 | 248 |
| 10000 | es | radio 3 | Invertido | 83.7 | 596.4 | 0.129 | 1.0 | 2780 |
| 10000 | es | 10 vecinos | Filtrado | 100.0 | 0.0 | 0.436 | 0.0 | – |
| 10000 | es | 10 vecinos | BKT | 100.0 | 4.6 | 0.418 | 0.7 | 254 |
| 10000 | es | 10 vecinos | FQA 24 | 100.0 | 13.0 | 0.393 | 0.6 | 298 |
| 10000 | es | 10 vecinos | FQT 64 | 100.0 | 4.0 | 0.339 | 0.7 | 41 |
| 10000 | es | 10 vecinos | Completo | 89.6 | 59.7 | 0.106 | 0.7 | 182 |
| 10000 | es | 10 vecinos | Invertido | 94.3 | 597.7 | 0.132 | 1.0 | 1963 |
| 100000 | es | radio 1 | Filtrado | 100.0 | 0.0 | 0.947 | 0.0 | – |
| 100000 | es | radio 1 | BKT | 100.0 | 71.0 | 0.240 | 7.5 | 101 |
| 100000 | es | radio 1 | FQA 24 | 100.0 | 155.1 | 0.148 | 6.8 | 195 |
| 100000 | es | radio 1 | FQT 64 | 100.0 | 54.8 | 0.172 | 7.0 | 71 |
| 100000 | es | radio 1 | Completo | 99.7 | 687.7 | 0.753 | 6.9 | 3531 |
| 100000 | es | radio 1 | Invertido | 99.8 | 7175.7 | 0.452 | 9.9 | 14486 |
| 100000 | es | radio 2 | Filtrado | 100.0 | 0.0 | 1.884 | 0.0 | – |
| 100000 | es | radio 2 | BKT | 100.0 | 70.4 | 1.634 | 7.5 | 282 |
| 100000 | es | radio 2 | FQA 24 | 100.0 | 154.7 | 1.121 | 6.8 | 203 |
| 100000 | es | radio 2 | FQT 64 | 100.0 | 55.0 | 1.056 | 7.0 | 67 |
| 100000 | es | radio 2 | Completo | 93.9 | 672.8 | 0.822 | 6.9 | 634 |
| 100000 | es | radio 2 | Invertido | 96.1 | 7197.4 | 0.524 | 9.9 | 5295 |
| 100000 | es | radio 3 | Filtrado | 100.0 | 0.0 | 3.212 | 0.0 | – |
| 100000 | es | radio 3 | BKT | 100.0 | 70.6 | 3.589 | 7.5 | – |
| 100000 | es | radio 3 | FQA 24 | 100.0 | 156.5 | 3.051 | 6.8 | 969 |
| 100000 | es | radio 3 | FQT 64 | 100.0 | 54.5 | 2.552 | 7.0 | 83 |
| 100000 | es | radio 3 | Completo | 84.5 | 676.9 | 0.903 | 6.9 | 294 |
| 100000 | es | radio 3 | Invertido | 84.6 | 7160.5 | 0.608 | 9.9 | 2750 |
| 100000 | es | 10 vecinos | Filtrado | 100.0 | 0.0 | 2.860 | 0.0 | – |
| 100000 | es | 10 vecinos | BKT | 100.0 | 70.5 | 2.145 | 7.5 | 99 |
| 100000 | es | 10 vecinos | FQA 24 | 100.0 | 154.9 | 1.823 | 6.8 | 150 |
| 100000 | es | 10 vecinos | FQT 64 | 100.0 | 54.7 | 1.599 | 7.0 | 44 |
| 100000 | es | 10 vecinos | Completo | 94.3 | 676.7 | 0.880 | 6.9 | 342 |
| 100000 | es | 10 vecinos | Invertido | 97.5 | 7163.1 | 0.570 | 9.9 | 3129 |
| 1000000 | es | radio 1 | Filtrado | 100.0 | 0.0 | 8.992 | 0.0 | – |
| 1000000 | es | radio 1 | BKT | 100.0 | 1565.9 | 1.303 | 77.9 | 204 |
| 1000000 | es | radio 1 | FQA 24 | 100.0 | 1852.4 | 0.831 | 70.3 | 227 |
| 1000000 | es | radio 1 | FQT 64 | 100.0 | 950.7 | 1.060 | 72.8 | 120 |
| 1000000 | es | radio 1 | Completo | 99.8 | 7551.8 | 9.093 | 68.7 | – |
| 1000000 | es | radio 1 | Invertido | 99.8 | 83859.9 | 4.447 | 100.9 | 18451 |
| 1000000 | es | radio 2 | Filtrado | 100.0 | 0.0 | 17.996 | 0.0 | – |
| 1000000 | es | radio 2 | BKT | 100.0 | 1515.8 | 13.493 | 77.9 | 337 |
| 1000000 | es | radio 2 | FQA 24 | 100.0 | 1865.0 | 9.717 | 70.3 | 226 |
| 1000000 | es | radio 2 | FQT 64 | 100.0 | 941.2 | 9.076 | 72.8 | 106 |
| 1000000 | es | radio 2 | Completo | 95.9 | 7625.5 | 10.124 | 68.7 | 969 |
| 1000000 | es | radio 2 | Invertido | 97.1 | 82007.0 | 5.613 | 100.9 | 6623 |
| 1000000 | es | radio 3 | Filtrado | 100.0 | 0.0 | 30.885 | 0.0 | – |
| 1000000 | es | radio 3 | BKT | 100.0 | 1490.1 | 32.421 | 77.9 | – |
| 1000000 | es | radio 3 | FQA 24 | 100.0 | 1852.0 | 28.669 | 70.3 | 836 |
| 1000000 | es | radio 3 | FQT 64 | 100.0 | 935.0 | 22.911 | 72.8 | 118 |
| 1000000 | es | radio 3 | Completo | 86.3 | 7545.1 | 11.091 | 68.7 | 382 |
| 1000000 | es | radio 3 | Invertido | 86.3 | 81858.7 | 6.635 | 100.9 | 3376 |
| 1000000 | es | 10 vecinos | Filtrado | 100.0 | 0.0 | 18.838 | 0.0 | – |
| 1000000 | es | 10 vecinos | BKT | 100.0 | 1491.6 | 6.569 | 77.9 | 122 |
| 1000000 | es | 10 vecinos | FQA 24 | 100.0 | 1853.6 | 5.310 | 70.3 | 138 |
| 1000000 | es | 10 vecinos | FQT 64 | 100.0 | 928.8 | 5.010 | 72.8 | 68 |
| 1000000 | es | 10 vecinos | Completo | 98.8 | 7594.0 | 10.145 | 68.7 | 874 |
| 1000000 | es | 10 vecinos | Invertido | 99.6 | 81922.0 | 5.274 | 100.9 | 6040 |
| 10000 | en | radio 1 | Filtrado | 100.0 | 0.0 | 0.104 | 0.0 | – |
| 10000 | en | radio 1 | BKT | 100.0 | 4.3 | 0.052 | 0.7 | 83 |
| 10000 | en | radio 1 | FQA 24 | 100.0 | 11.0 | 0.031 | 0.6 | 152 |
| 10000 | en | radio 1 | FQT 64 | 100.0 | 3.7 | 0.034 | 0.6 | 55 |
| 10000 | en | radio 1 | Completo | 98.0 | 55.2 | 0.085 | 0.7 | 3049 |
| 10000 | en | radio 1 | Invertido | 97.8 | 542.7 | 0.111 | 1.0 | – |
| 10000 | en | radio 2 | Filtrado | 100.0 | 0.0 | 0.197 | 0.0 | – |
| 10000 | en | radio 2 | BKT | 100.0 | 4.2 | 0.204 | 0.7 | – |
| 10000 | en | radio 2 | FQA 24 | 100.0 | 11.0 | 0.143 | 0.6 | 206 |
| 10000 | en | radio 2 | FQT 64 | 100.0 | 3.7 | 0.136 | 0.6 | 61 |
| 10000 | en | radio 2 | Completo | 95.2 | 55.2 | 0.094 | 0.7 | 534 |
| 10000 | en | radio 2 | Invertido | 96.7 | 541.7 | 0.118 | 1.0 | 6888 |
| 10000 | en | radio 3 | Filtrado | 100.0 | 0.0 | 0.331 | 0.0 | – |
| 10000 | en | radio 3 | BKT | 100.0 | 4.2 | 0.381 | 0.7 | – |
| 10000 | en | radio 3 | FQA 24 | 100.0 | 11.1 | 0.337 | 0.6 | – |
| 10000 | en | radio 3 | FQT 64 | 100.0 | 3.8 | 0.286 | 0.6 | 84 |
| 10000 | en | radio 3 | Completo | 81.1 | 55.2 | 0.101 | 0.7 | 241 |
| 10000 | en | radio 3 | Invertido | 83.7 | 542.0 | 0.126 | 1.0 | 2651 |
| 10000 | en | 10 vecinos | Filtrado | 100.0 | 0.0 | 0.435 | 0.0 | – |
| 10000 | en | 10 vecinos | BKT | 100.0 | 4.2 | 0.404 | 0.7 | 134 |
| 10000 | en | 10 vecinos | FQA 24 | 100.0 | 11.0 | 0.410 | 0.6 | 430 |
| 10000 | en | 10 vecinos | FQT 64 | 100.0 | 3.8 | 0.342 | 0.6 | 41 |
| 10000 | en | 10 vecinos | Completo | 87.4 | 55.2 | 0.106 | 0.7 | 168 |
| 10000 | en | 10 vecinos | Invertido | 93.9 | 544.0 | 0.131 | 1.0 | 1786 |
| 100000 | en | radio 1 | Filtrado | 100.0 | 0.0 | 0.993 | 0.0 | – |
| 100000 | en | radio 1 | BKT | 100.0 | 65.9 | 0.255 | 7.3 | 90 |
| 100000 | en | radio 1 | FQA 24 | 100.0 | 125.4 | 0.168 | 6.5 | 152 |
| 100000 | en | radio 1 | FQT 64 | 100.0 | 51.2 | 0.181 | 6.8 | 64 |
| 100000 | en | radio 1 | Completo | 97.0 | 603.9 | 0.734 | 6.9 | 2328 |
| 100000 | en | radio 1 | Invertido | 99.2 | 6376.0 | 0.444 | 9.6 | 11608 |
| 100000 | en | radio 2 | Filtrado | 100.0 | 0.0 | 1.913 | 0.0 | – |
| 100000 | en | radio 2 | BKT | 100.0 | 65.6 | 1.628 | 7.3 | 230 |
| 100000 | en | radio 2 | FQA 24 | 100.0 | 125.1 | 1.223 | 6.5 | 182 |
| 100000 | en | radio 2 | FQT 64 | 100.0 | 50.8 | 1.095 | 6.8 | 63 |
| 100000 | en | radio 2 | Completo | 93.3 | 604.4 | 0.810 | 6.9 | 549 |
| 100000 | en | radio 2 | Invertido | 97.1 | 6401.1 | 0.514 | 9.6 | 4577 |
| 100000 | en | radio 3 | Filtrado | 100.0 | 0.0 | 3.247 | 0.0 | – |
| 100000 | en | radio 3 | BKT | 100.0 | 66.0 | 3.436 | 7.3 | – |
| 100000 | en | radio 3 | FQA 24 | 100.0 | 125.0 | 3.127 | 6.5 | 1043 |
| 100000 | en | radio 3 | FQT 64 | 100.0 | 50.9 | 2.563 | 6.8 | 75 |
| 100000 | en | radio 3 | Completo | 82.7 | 604.3 | 0.894 | 6.9 | 257 |
| 100000 | en | radio 3 | Invertido | 84.0 | 6380.6 | 0.597 | 9.6 | 2409 |
| 100000 | en | 10 vecinos | Filtrado | 100.0 | 0.0 | 3.213 | 0.0 | – |
| 100000 | en | 10 vecinos | BKT | 100.0 | 65.6 | 2.379 | 7.3 | 79 |
| 100000 | en | 10 vecinos | FQA 24 | 100.0 | 125.0 | 2.296 | 6.5 | 137 |
| 100000 | en | 10 vecinos | FQT 64 | 100.0 | 50.9 | 1.927 | 6.8 | 40 |
| 100000 | en | 10 vecinos | Completo | 92.7 | 604.0 | 0.889 | 6.9 | 260 |
| 100000 | en | 10 vecinos | Invertido | 97.7 | 6377.5 | 0.577 | 9.6 | 2420 |
| 1000000 | en | radio 1 | Filtrado | 100.0 | 0.0 | 9.852 | 0.0 | – |
| 1000000 | en | radio 1 | BKT | 100.0 | 1571.4 | 1.546 | 76.1 | 190 |
| 1000000 | en | radio 1 | FQA 24 | 100.0 | 1680.5 | 1.171 | 68.5 | 194 |
| 1000000 | en | radio 1 | FQT 64 | 100.0 | 941.7 | 1.112 | 71.0 | 108 |
| 1000000 | en | radio 1 | Completo | 100.0 | 7085.7 | 9.083 | 68.7 | 9211 |
| 1000000 | en | radio 1 | Invertido | 100.0 | 76339.4 | 4.328 | 99.0 | 13820 |
| 1000000 | en | radio 2 | Filtrado | 100.0 | 0.0 | 18.946 | 0.0 | – |
| 1000000 | en | radio 2 | BKT | 100.0 | 1499.4 | 14.806 | 76.1 | 363 |
| 1000000 | en | radio 2 | FQA 24 | 100.0 | 1687.4 | 11.956 | 68.5 | 242 |
| 1000000 | en | radio 2 | FQT 64 | 100.0 | 928.3 | 9.691 | 71.0 | 101 |
| 1000000 | en | radio 2 | Completo | 94.6 | 7092.3 | 10.078 | 68.7 | 800 |
| 1000000 | en | radio 2 | Invertido | 96.9 | 76167.0 | 5.481 | 99.0 | 5657 |
| 1000000 | en | radio 3 | Filtrado | 100.0 | 0.0 | 31.935 | 0.0 | – |
| 1000000 | en | radio 3 | BKT | 100.0 | 1505.5 | 34.193 | 76.1 | – |
| 1000000 | en | radio 3 | FQA 24 | 100.0 | 1675.7 | 31.501 | 68.5 | 3869 |
| 1000000 | en | radio 3 | FQT 64 | 100.0 | 909.9 | 24.102 | 71.0 | 117 |
| 1000000 | en | radio 3 | Completo | 85.9 | 7139.4 | 11.099 | 68.7 | 343 |
| 1000000 | en | radio 3 | Invertido | 85.9 | 76301.4 | 6.413 | 99.0 | 2990 |
| 1000000 | en | 10 vecinos | Filtrado | 100.0 | 0.0 | 20.809 | 0.0 | – |
| 1000000 | en | 10 vecinos | BKT | 100.0 | 1493.8 | 8.935 | 76.1 | 126 |
| 1000000 | en | 10 vecinos | FQA 24 | 100.0 | 1685.9 | 8.030 | 68.5 | 132 |
| 1000000 | en | 10 vecinos | FQT 64 | 100.0 | 921.9 | 6.407 | 71.0 | 65 |
| 1000000 | en | 10 vecinos | Completo | 97.5 | 7100.4 | 10.152 | 68.7 | 667 |
| 1000000 | en | 10 vecinos | Invertido | 99.6 | 76517.6 | 5.433 | 99.0 | 4977 |
