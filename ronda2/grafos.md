# Grafos de vecinos · resultados

| Colección | Documentos indexados | Consultas apartadas |
| --- | ---: | ---: |
| SQuAD, inglés | 20658 | 300 |
| MessIRve, español | 160064 | 300 |

## Construcción

Todos parten de los 64 vecinos exactos de cada documento.

| Colección | Grafo | Enlaces por documento | Buscar vecinos s | Elegir enlaces s | MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| SQuAD, inglés | hsp | 22.2 | 0.6 | 0.07 | 21 |
| SQuAD, inglés | knn-4 | 6.0 | 0.6 | 0.00 | 15 |
| SQuAD, inglés | knn-8 | 11.6 | 0.6 | 0.01 | 17 |
| SQuAD, inglés | knn-16 | 22.5 | 0.6 | 0.02 | 21 |
| SQuAD, inglés | knn-32 | 43.6 | 0.6 | 0.03 | 29 |
| MessIRve, español | hsp | 23.4 | 25.5 | 0.51 | 130 |
| MessIRve, español | knn-4 | 6.3 | 25.5 | 0.05 | 82 |
| MessIRve, español | knn-8 | 12.3 | 25.5 | 0.09 | 98 |
| MessIRve, español | knn-16 | 24.1 | 25.5 | 0.16 | 130 |
| MessIRve, español | knn-32 | 47.3 | 25.5 | 0.30 | 194 |

## Búsqueda

| Colección | Grafo | Documentos visitados | Recall@10 | p50 ms |
| --- | --- | ---: | ---: | ---: |
| SQuAD, inglés | exacto | | 100 % | 0.238 |
| SQuAD, inglés | hsp | 500 | 90.2 % | 0.092 |
| SQuAD, inglés | hsp | 1000 | 97.4 % | 0.142 |
| SQuAD, inglés | hsp | 2000 | 99.3 % | 0.251 |
| SQuAD, inglés | hsp | 4000 | 99.7 % | 0.487 |
| SQuAD, inglés | hsp | 8000 | 100.0 % | 0.952 |
| SQuAD, inglés | knn-4 | 500 | 74.8 % | 0.091 |
| SQuAD, inglés | knn-4 | 1000 | 87.7 % | 0.153 |
| SQuAD, inglés | knn-4 | 2000 | 95.2 % | 0.284 |
| SQuAD, inglés | knn-4 | 4000 | 97.5 % | 0.550 |
| SQuAD, inglés | knn-4 | 8000 | 99.3 % | 1.108 |
| SQuAD, inglés | knn-8 | 500 | 83.6 % | 0.089 |
| SQuAD, inglés | knn-8 | 1000 | 92.6 % | 0.146 |
| SQuAD, inglés | knn-8 | 2000 | 97.3 % | 0.265 |
| SQuAD, inglés | knn-8 | 4000 | 98.5 % | 0.510 |
| SQuAD, inglés | knn-8 | 8000 | 99.5 % | 1.035 |
| SQuAD, inglés | knn-16 | 500 | 84.8 % | 0.087 |
| SQuAD, inglés | knn-16 | 1000 | 94.9 % | 0.143 |
| SQuAD, inglés | knn-16 | 2000 | 98.1 % | 0.258 |
| SQuAD, inglés | knn-16 | 4000 | 99.1 % | 0.493 |
| SQuAD, inglés | knn-16 | 8000 | 99.6 % | 0.985 |
| SQuAD, inglés | knn-32 | 500 | 83.2 % | 0.098 |
| SQuAD, inglés | knn-32 | 1000 | 95.9 % | 0.141 |
| SQuAD, inglés | knn-32 | 2000 | 98.4 % | 0.247 |
| SQuAD, inglés | knn-32 | 4000 | 99.4 % | 0.475 |
| SQuAD, inglés | knn-32 | 8000 | 99.9 % | 0.929 |
| MessIRve, español | exacto | | 100 % | 1.243 |
| MessIRve, español | hsp | 500 | 60.9 % | 0.126 |
| MessIRve, español | hsp | 1000 | 81.1 % | 0.221 |
| MessIRve, español | hsp | 2000 | 92.7 % | 0.407 |
| MessIRve, español | hsp | 4000 | 96.6 % | 0.700 |
| MessIRve, español | hsp | 8000 | 98.3 % | 1.385 |
| MessIRve, español | knn-4 | 500 | 42.8 % | 0.132 |
| MessIRve, español | knn-4 | 1000 | 62.9 % | 0.217 |
| MessIRve, español | knn-4 | 2000 | 77.8 % | 0.414 |
| MessIRve, español | knn-4 | 4000 | 86.3 % | 0.814 |
| MessIRve, español | knn-4 | 8000 | 90.6 % | 2.113 |
| MessIRve, español | knn-8 | 500 | 53.6 % | 0.154 |
| MessIRve, español | knn-8 | 1000 | 72.8 % | 0.261 |
| MessIRve, español | knn-8 | 2000 | 86.0 % | 0.458 |
| MessIRve, español | knn-8 | 4000 | 93.1 % | 0.865 |
| MessIRve, español | knn-8 | 8000 | 96.3 % | 1.577 |
| MessIRve, español | knn-16 | 500 | 50.1 % | 0.122 |
| MessIRve, español | knn-16 | 1000 | 75.6 % | 0.202 |
| MessIRve, español | knn-16 | 2000 | 87.6 % | 0.447 |
| MessIRve, español | knn-16 | 4000 | 95.0 % | 0.784 |
| MessIRve, español | knn-16 | 8000 | 97.0 % | 1.415 |
| MessIRve, español | knn-32 | 500 | 44.0 % | 0.141 |
| MessIRve, español | knn-32 | 1000 | 73.4 % | 0.239 |
| MessIRve, español | knn-32 | 2000 | 87.0 % | 0.424 |
| MessIRve, español | knn-32 | 4000 | 94.9 % | 0.761 |
| MessIRve, español | knn-32 | 8000 | 97.7 % | 1.637 |
