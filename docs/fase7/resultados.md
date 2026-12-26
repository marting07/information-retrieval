# Grafos de vecinos · resultados

| Colección | Documentos indexados | Consultas apartadas |
| --- | ---: | ---: |
| SQuAD, inglés | 20658 | 300 |
| MessIRve, español | 160064 | 300 |

## Construcción

Todos parten de los 64 vecinos exactos de cada documento.

| Colección | Grafo | Enlaces por documento | Buscar vecinos s | Elegir enlaces s | MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| SQuAD, inglés | hsp | 22.2 | 1.4 | 0.11 | 21 |
| SQuAD, inglés | knn-4 | 6.0 | 1.4 | 0.01 | 15 |
| SQuAD, inglés | knn-8 | 11.6 | 1.4 | 0.01 | 17 |
| SQuAD, inglés | knn-16 | 22.5 | 1.4 | 0.02 | 21 |
| SQuAD, inglés | knn-32 | 43.6 | 1.4 | 0.04 | 29 |
| MessIRve, español | hsp | 23.4 | 67.2 | 0.99 | 130 |
| MessIRve, español | knn-4 | 6.3 | 67.2 | 0.06 | 82 |
| MessIRve, español | knn-8 | 12.3 | 67.2 | 0.11 | 98 |
| MessIRve, español | knn-16 | 24.1 | 67.2 | 0.20 | 130 |
| MessIRve, español | knn-32 | 47.3 | 67.2 | 0.35 | 194 |

## Búsqueda

| Colección | Grafo | Documentos visitados | Recall@10 | p50 ms |
| --- | --- | ---: | ---: | ---: |
| SQuAD, inglés | exacto | | 100 % | 0.287 |
| SQuAD, inglés | hsp | 500 | 90.2 % | 0.157 |
| SQuAD, inglés | hsp | 1000 | 97.4 % | 0.266 |
| SQuAD, inglés | hsp | 2000 | 99.3 % | 0.506 |
| SQuAD, inglés | hsp | 4000 | 99.7 % | 0.987 |
| SQuAD, inglés | hsp | 8000 | 100.0 % | 1.916 |
| SQuAD, inglés | knn-4 | 500 | 74.8 % | 0.160 |
| SQuAD, inglés | knn-4 | 1000 | 87.7 % | 0.283 |
| SQuAD, inglés | knn-4 | 2000 | 95.2 % | 0.557 |
| SQuAD, inglés | knn-4 | 4000 | 97.5 % | 1.085 |
| SQuAD, inglés | knn-4 | 8000 | 99.3 % | 2.189 |
| SQuAD, inglés | knn-8 | 500 | 83.6 % | 0.159 |
| SQuAD, inglés | knn-8 | 1000 | 92.6 % | 0.280 |
| SQuAD, inglés | knn-8 | 2000 | 97.3 % | 0.545 |
| SQuAD, inglés | knn-8 | 4000 | 98.5 % | 1.063 |
| SQuAD, inglés | knn-8 | 8000 | 99.5 % | 2.098 |
| SQuAD, inglés | knn-16 | 500 | 84.8 % | 0.167 |
| SQuAD, inglés | knn-16 | 1000 | 94.9 % | 0.276 |
| SQuAD, inglés | knn-16 | 2000 | 98.1 % | 0.517 |
| SQuAD, inglés | knn-16 | 4000 | 99.1 % | 1.010 |
| SQuAD, inglés | knn-16 | 8000 | 99.6 % | 1.990 |
| SQuAD, inglés | knn-32 | 500 | 83.2 % | 0.162 |
| SQuAD, inglés | knn-32 | 1000 | 95.9 % | 0.262 |
| SQuAD, inglés | knn-32 | 2000 | 98.4 % | 0.483 |
| SQuAD, inglés | knn-32 | 4000 | 99.4 % | 0.948 |
| SQuAD, inglés | knn-32 | 8000 | 99.9 % | 1.911 |
| MessIRve, español | exacto | | 100 % | 1.572 |
| MessIRve, español | hsp | 500 | 60.9 % | 0.207 |
| MessIRve, español | hsp | 1000 | 81.1 % | 0.320 |
| MessIRve, español | hsp | 2000 | 92.7 % | 0.612 |
| MessIRve, español | hsp | 4000 | 96.6 % | 1.111 |
| MessIRve, español | hsp | 8000 | 98.3 % | 2.143 |
| MessIRve, español | knn-4 | 500 | 42.8 % | 0.215 |
| MessIRve, español | knn-4 | 1000 | 62.9 % | 0.382 |
| MessIRve, español | knn-4 | 2000 | 77.8 % | 0.810 |
| MessIRve, español | knn-4 | 4000 | 86.3 % | 1.374 |
| MessIRve, español | knn-4 | 8000 | 90.6 % | 2.693 |
| MessIRve, español | knn-8 | 500 | 53.6 % | 0.212 |
| MessIRve, español | knn-8 | 1000 | 72.8 % | 0.357 |
| MessIRve, español | knn-8 | 2000 | 86.0 % | 0.736 |
| MessIRve, español | knn-8 | 4000 | 93.1 % | 1.334 |
| MessIRve, español | knn-8 | 8000 | 96.3 % | 2.507 |
| MessIRve, español | knn-16 | 500 | 50.1 % | 0.234 |
| MessIRve, español | knn-16 | 1000 | 75.6 % | 0.397 |
| MessIRve, español | knn-16 | 2000 | 87.6 % | 0.729 |
| MessIRve, español | knn-16 | 4000 | 95.0 % | 1.339 |
| MessIRve, español | knn-16 | 8000 | 97.0 % | 2.302 |
| MessIRve, español | knn-32 | 500 | 44.0 % | 0.204 |
| MessIRve, español | knn-32 | 1000 | 73.4 % | 0.320 |
| MessIRve, español | knn-32 | 2000 | 87.0 % | 0.577 |
| MessIRve, español | knn-32 | 4000 | 94.9 % | 1.093 |
| MessIRve, español | knn-32 | 8000 | 97.7 % | 2.236 |
