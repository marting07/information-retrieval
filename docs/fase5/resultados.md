# kd-tree · resultados

## Referencia: coseno con todos los términos

| Colección | Documentos | Consultas | p50 ms |
| --- | ---: | ---: | ---: |
| SQuAD, inglés | 20958 | 300 | 0.328 |
| MessIRve, español | 160364 | 300 | 2.605 |

## Vectores reducidos

| Colección | Proyección | D | Documentos con vector | Distancias del kd-tree frente al barrido | Barrido p50 ms | kd-tree p50 ms | Vecinos conservados | Construcción ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SQuAD, inglés | Términos | 2 | 14.2 % | 58.13 % | 0.029 | 0.022 | 0.0 % | 0 |
| SQuAD, inglés | Términos | 4 | 32.8 % | 16.49 % | 0.045 | 0.014 | 0.0 % | 1 |
| SQuAD, inglés | Términos | 8 | 46.7 % | 16.42 % | 0.053 | 0.020 | 0.3 % | 1 |
| SQuAD, inglés | Términos | 16 | 62.9 % | 48.01 % | 0.068 | 0.061 | 0.7 % | 2 |
| SQuAD, inglés | Términos | 32 | 91.5 % | 64.29 % | 0.120 | 0.155 | 1.9 % | 4 |
| SQuAD, inglés | Términos | 64 | 99.2 % | 93.71 % | 0.232 | 0.336 | 3.3 % | 8 |
| SQuAD, inglés | Dispersión | 2 | 100.0 % | 0.12 % | 0.068 | 0.001 | 0.1 % | 3 |
| SQuAD, inglés | Dispersión | 4 | 100.0 % | 0.60 % | 0.079 | 0.003 | 0.1 % | 3 |
| SQuAD, inglés | Dispersión | 8 | 100.0 % | 9.68 % | 0.085 | 0.016 | 0.2 % | 3 |
| SQuAD, inglés | Dispersión | 16 | 100.0 % | 83.34 % | 0.103 | 0.122 | 0.4 % | 4 |
| SQuAD, inglés | Dispersión | 32 | 100.0 % | 100.00 % | 0.136 | 0.194 | 1.1 % | 7 |
| SQuAD, inglés | Dispersión | 64 | 100.0 % | 100.00 % | 0.222 | 0.321 | 3.3 % | 12 |
| MessIRve, español | Términos | 2 | 36.2 % | 72.24 % | 0.802 | 0.445 | 0.0 % | 2 |
| MessIRve, español | Términos | 4 | 47.4 % | 28.24 % | 0.787 | 0.337 | 0.0 % | 7 |
| MessIRve, español | Términos | 8 | 63.7 % | 15.06 % | 0.605 | 0.233 | 0.0 % | 14 |
| MessIRve, español | Términos | 16 | 87.4 % | 11.59 % | 0.879 | 0.214 | 0.2 % | 37 |
| MessIRve, español | Términos | 32 | 94.7 % | 52.20 % | 1.027 | 1.141 | 0.7 % | 70 |
| MessIRve, español | Términos | 64 | 98.6 % | 87.91 % | 5.419 | 7.302 | 1.2 % | 130 |
| MessIRve, español | Dispersión | 2 | 100.0 % | 0.02 % | 0.537 | 0.003 | 0.0 % | 52 |
| MessIRve, español | Dispersión | 4 | 100.0 % | 0.08 % | 0.621 | 0.005 | 0.0 % | 59 |
| MessIRve, español | Dispersión | 8 | 100.0 % | 1.85 % | 0.732 | 0.038 | 0.0 % | 38 |
| MessIRve, español | Dispersión | 16 | 100.0 % | 47.96 % | 1.006 | 1.217 | 0.1 % | 109 |
| MessIRve, español | Dispersión | 32 | 100.0 % | 99.48 % | 1.111 | 1.879 | 0.6 % | 118 |
| MessIRve, español | Dispersión | 64 | 100.0 % | 100.00 % | 5.917 | 6.219 | 1.8 % | 180 |
