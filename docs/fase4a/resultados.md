# TF-IDF y BM25 · resultados

## Índices

| Colección | Documentos | Consultas | Términos | Entradas | Construcción ms | MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SciFact, inglés | 5183 | 300 | 35943 | 633947 | 263.9 | 8.4 |
| SQuAD, inglés | 20958 | 10570 | 82878 | 1652063 | 605.9 | 17.2 |
| XQuAD, español | 240 | 1190 | 7751 | 20660 | 7.9 | 0.4 |
| XQuAD, inglés | 240 | 1190 | 6898 | 19530 | 6.9 | 0.4 |

## Calidad y tiempo

| Colección | Modelo | nDCG@10 | MRR@10 | Recall@10 | Recall@100 | p50 ms | p95 ms | Documentos con algún término |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SciFact, inglés | tfidf | 0.631 | 0.590 | 0.788 | 0.887 | 0.182 | 0.274 | 92.3 % |
| SciFact, inglés | bm25 | 0.663 | 0.631 | 0.788 | 0.883 | 0.133 | 0.192 | 92.3 % |
| SQuAD, inglés | tfidf | 0.735 | 0.691 | 0.871 | 0.969 | 0.542 | 0.880 | 90.7 % |
| SQuAD, inglés | bm25 | 0.802 | 0.770 | 0.901 | 0.969 | 0.359 | 0.481 | 90.7 % |
| XQuAD, español | tfidf | 0.944 | 0.929 | 0.989 | 0.997 | 0.024 | 0.032 | 98.0 % |
| XQuAD, español | bm25 | 0.949 | 0.937 | 0.987 | 0.997 | 0.019 | 0.024 | 98.0 % |
| XQuAD, inglés | tfidf | 0.955 | 0.943 | 0.992 | 0.997 | 0.020 | 0.028 | 91.2 % |
| XQuAD, inglés | bm25 | 0.959 | 0.949 | 0.992 | 0.997 | 0.017 | 0.022 | 91.2 % |
