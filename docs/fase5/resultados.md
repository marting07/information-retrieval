# kd-tree · resultados

## Referencia: coseno con todos los términos

| Colección | Documentos | Consultas | p50 ms |
| --- | ---: | ---: | ---: |
| SQuAD, inglés | 20958 | 300 | 0.211 |
| MessIRve, español | 160364 | 300 | 1.181 |

## Vectores reducidos

| Colección | Proyección | D | Documentos con vector | Distancias del kd-tree frente al barrido | Barrido p50 ms | kd-tree p50 ms | Vecinos conservados | Construcción ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SQuAD, inglés | Términos | 2 | 14.2 % | 58.13 % | 0.020 | 0.014 | 0.0 % | 0 |
| SQuAD, inglés | Términos | 4 | 32.8 % | 16.49 % | 0.037 | 0.009 | 0.0 % | 0 |
| SQuAD, inglés | Términos | 8 | 46.7 % | 16.42 % | 0.047 | 0.019 | 0.3 % | 1 |
| SQuAD, inglés | Términos | 16 | 62.9 % | 48.01 % | 0.055 | 0.050 | 0.7 % | 1 |
| SQuAD, inglés | Términos | 32 | 91.5 % | 64.29 % | 0.092 | 0.103 | 1.9 % | 3 |
| SQuAD, inglés | Términos | 64 | 99.2 % | 93.71 % | 0.142 | 0.189 | 3.3 % | 5 |
| SQuAD, inglés | Dispersión | 2 | 100.0 % | 0.12 % | 0.078 | 0.001 | 0.1 % | 2 |
| SQuAD, inglés | Dispersión | 4 | 100.0 % | 0.60 % | 0.077 | 0.002 | 0.1 % | 3 |
| SQuAD, inglés | Dispersión | 8 | 100.0 % | 9.68 % | 0.078 | 0.014 | 0.2 % | 2 |
| SQuAD, inglés | Dispersión | 16 | 100.0 % | 83.34 % | 0.080 | 0.094 | 0.4 % | 3 |
| SQuAD, inglés | Dispersión | 32 | 100.0 % | 100.00 % | 0.099 | 0.135 | 1.1 % | 4 |
| SQuAD, inglés | Dispersión | 64 | 100.0 % | 100.00 % | 0.143 | 0.187 | 3.3 % | 6 |
| MessIRve, español | Términos | 2 | 36.2 % | 72.24 % | 0.387 | 0.277 | 0.0 % | 1 |
| MessIRve, español | Términos | 4 | 47.4 % | 28.24 % | 0.734 | 0.230 | 0.0 % | 4 |
| MessIRve, español | Términos | 8 | 63.7 % | 15.06 % | 0.461 | 0.184 | 0.0 % | 9 |
| MessIRve, español | Términos | 16 | 87.4 % | 11.59 % | 0.528 | 0.103 | 0.2 % | 22 |
| MessIRve, español | Términos | 32 | 94.7 % | 52.20 % | 0.719 | 0.604 | 0.7 % | 30 |
| MessIRve, español | Términos | 64 | 98.6 % | 87.91 % | 1.051 | 1.626 | 1.2 % | 47 |
| MessIRve, español | Dispersión | 2 | 100.0 % | 0.02 % | 0.569 | 0.001 | 0.0 % | 22 |
| MessIRve, español | Dispersión | 4 | 100.0 % | 0.08 % | 0.570 | 0.003 | 0.0 % | 24 |
| MessIRve, español | Dispersión | 8 | 100.0 % | 1.85 % | 0.573 | 0.022 | 0.0 % | 23 |
| MessIRve, español | Dispersión | 16 | 100.0 % | 47.96 % | 0.589 | 0.456 | 0.1 % | 28 |
| MessIRve, español | Dispersión | 32 | 100.0 % | 99.48 % | 0.737 | 1.177 | 0.6 % | 37 |
| MessIRve, español | Dispersión | 64 | 100.0 % | 100.00 % | 1.073 | 2.102 | 1.8 % | 57 |
