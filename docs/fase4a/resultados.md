# TF-IDF y BM25 · resultados

## Índices

| Colección | Documentos | Consultas | Términos | Entradas | Construcción ms | MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SciFact, inglés | 5183 | 300 | 35943 | 633947 | 253.5 | 8.4 |
| SQuAD, inglés | 20958 | 10570 | 82878 | 1652063 | 559.0 | 17.2 |
| XQuAD, español | 240 | 1190 | 7751 | 20660 | 7.7 | 0.4 |
| XQuAD, inglés | 240 | 1190 | 6898 | 19530 | 6.6 | 0.4 |
| MessIRve, español | 160364 | 8099 | 241841 | 8278139 | 3035.0 | 73.1 |

## Calidad y tiempo

| Colección | Modelo | nDCG@10 | MRR@10 | Recall@10 | Recall@100 | p50 ms | p95 ms | Documentos con algún término |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SciFact, inglés | tfidf | 0.631 | 0.590 | 0.788 | 0.887 | 0.101 | 0.128 | 92.3 % |
| SciFact, inglés | bm25 | 0.663 | 0.631 | 0.788 | 0.883 | 0.116 | 0.159 | 92.3 % |
| SQuAD, inglés | tfidf | 0.735 | 0.691 | 0.871 | 0.969 | 0.248 | 0.304 | 90.7 % |
| SQuAD, inglés | bm25 | 0.802 | 0.770 | 0.901 | 0.969 | 0.293 | 0.398 | 90.7 % |
| XQuAD, español | tfidf | 0.944 | 0.929 | 0.989 | 0.997 | 0.015 | 0.018 | 98.0 % |
| XQuAD, español | bm25 | 0.949 | 0.937 | 0.987 | 0.997 | 0.015 | 0.019 | 98.0 % |
| XQuAD, inglés | tfidf | 0.955 | 0.943 | 0.992 | 0.997 | 0.017 | 0.020 | 91.2 % |
| XQuAD, inglés | bm25 | 0.959 | 0.949 | 0.992 | 0.997 | 0.015 | 0.020 | 91.2 % |
| MessIRve, español | tfidf | 0.312 | 0.261 | 0.476 | 0.680 | 1.511 | 1.900 | 78.4 % |
| MessIRve, español | bm25 | 0.350 | 0.302 | 0.502 | 0.680 | 1.809 | 2.716 | 78.4 % |
