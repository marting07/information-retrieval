# Escalabilidad · perfil completo · resultado parcial

Bloques confirmados 320 de 5600. Cada fila incluye solo semillas con las 1000 consultas y 3 repeticiones terminadas.
Las latencias están en ms. La razón divide la mediana del barrido entre la del BKT. Valores superiores a 1 favorecen al árbol. El ahorro mide distancias evitadas.

Máximo residente observado en procesos del motor hasta el último bloque confirmado de cada ejecución · 3.64 MiB.

| N | Idioma | Consulta | Semillas | Barrido p50 | p95 | BKT p50 | p95 | Razón | Ahorro |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10000 | en | knn 1 | 2 | 0.621 | 0.8798 | 0.0136 | 0.3832 | 45.644 | 90.38 % |
| 10000 | en | knn 5 | 2 | 0.6237 | 0.872 | 0.5553 | 0.7979 | 1.123 | 48.32 % |
| 10000 | en | knn 10 | 2 | 0.6265 | 0.8787 | 0.6606 | 0.8852 | 0.948 | 39.22 % |
| 10000 | en | knn 20 | 2 | 0.6275 | 0.8752 | 0.7087 | 0.938 | 0.885 | 31.46 % |
| 10000 | en | radio 0 | 2 | 0.6161 | 0.8569 | 0.001 | 0.002 | 591.25 | 99.93 % |
| 10000 | en | radio 1 | 2 | 0.6162 | 0.8565 | 0.072 | 0.1155 | 8.564 | 93.27 % |
| 10000 | en | radio 2 | 2 | 0.6175 | 0.859 | 0.3264 | 0.4565 | 1.892 | 68.66 % |
| 10000 | en | radio 3 | 2 | 0.6241 | 0.8966 | 0.5802 | 0.7336 | 1.076 | 43.78 % |
| 10000 | es | knn 1 | 2 | 0.6656 | 0.9603 | 0.0129 | 0.4058 | 51.697 | 90.86 % |
| 10000 | es | knn 5 | 2 | 0.6698 | 0.9643 | 0.6012 | 0.8722 | 1.114 | 46.86 % |
| 10000 | es | knn 10 | 2 | 0.6804 | 1.0167 | 0.7161 | 0.9666 | 0.95 | 36.29 % |
| 10000 | es | knn 20 | 2 | 0.6815 | 1.0012 | 0.7918 | 1.0388 | 0.861 | 27.6 % |
| 10000 | es | radio 0 | 2 | 0.6643 | 0.9541 | 0.001 | 0.0017 | 637.516 | 99.93 % |
| 10000 | es | radio 1 | 2 | 0.6658 | 0.9538 | 0.0782 | 0.1158 | 8.515 | 93.3 % |
| 10000 | es | radio 2 | 2 | 0.6653 | 0.9887 | 0.3815 | 0.4662 | 1.744 | 66.4 % |
| 10000 | es | radio 3 | 2 | 0.669 | 0.9929 | 0.6687 | 0.7605 | 1.0 | 39.89 % |
