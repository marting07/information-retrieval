# Fase 2d · Arreglo de consultas fijas (FQA)

¿Se puede recorrer el [FHFQT](../fase2c/README.md) sin guardar sus nodos? Con altura 16
y 100 000 palabras, aquel árbol crea 705 521 nodos, la mayoría con un solo hijo. Visitarlos
cuesta más que las distancias que evitan. El FQA conserva la misma información
en un arreglo ordenado.

[Motor](../../src/fqa.rs) · [Pruebas](../../tests/fqa.rs) · [Contrato](../arquitectura.md#índice-opcional-de-la-fase-2d)

## Ejemplo resuelto

Con el [diccionario](../../ejemplos/fqt.txt) **aa, ab, ac, bb, cc** y altura 2, los pivotes
son **aa** y **ab**. Cada palabra se resume en sus dos distancias y las filas
se ordenan. La consulta **ab** tiene la firma 1 0.

| Fila | Palabra | d a aa | d a ab | Con radio 1 |
| ---: | --- | ---: | ---: | --- |
| 1 | aa | 0 | 1 | Verificar |
| 2 | ab | 1 | 0 | Verificar |
| 3 | ac | 1 | 1 | Verificar |
| 4 | bb | 2 | 1 | Verificar |
| 5 | cc | 2 | 2 | Descartar, 2 − 0 supera 1 |

Una rama del árbol es un tramo de filas. La arista 1 de la raíz son las filas 2 y 3.
Se calculan seis distancias, dos a pivotes y cuatro a candidatos. A diferencia
del FHFQT, los pivotes no se reutilizan al verificar, por lo que en un diccionario
tan pequeño supera las cinco del barrido.

```sh
cargo build --release --locked --offline
printf 'ab\n' | ./target/release/proximidad --fqa 2 radio 1 ejemplos/fqt.txt
```

## Construcción y consulta

```text
tomar como pivotes las primeras H cadenas distintas
para cada línea, guardar sus H distancias en un byte cada una
ordenar las filas con una pasada de conteo por columna, de la última a la primera

calcular la firma de la consulta, sus H distancias
pendiente ← (todas las filas, nivel 0, cota 0)
mientras quede un tramo con cota ≤ radio, en k-NN el de menor cota
    si no quedan niveles o tiene a lo sumo 32 filas
        verificar las filas cuyas distancias restantes difieran de la firma en ≤ radio
    en otro caso
        partir el tramo por valor de la columna, con búsqueda binaria
        guardar cada parte cuya cota no supere el radio
```

La poda es la del FHFQT: d(q,x) ≥ |d(q,p) − d(x,p)| para cada pivote p. Las distancias
mayores que 255 se recortan en ambos lados. Recortar nunca aumenta la diferencia,
así que la cota sigue siendo válida.

La verificación usa la [distancia con límite](../fase1/README.md#distancia-con-límite) en el
radio actual. Las distancias a los pivotes se calculan completas, porque forman la firma.

## Costos

La construcción calcula N × H distancias. El índice ocupa N × H bytes, más un
identificador, un final de palabra y una copia contigua de las palabras. Cada consulta
calcula H distancias a pivotes más los candidatos. Partir un tramo añade dos búsquedas
binarias por rama.

## Medición preliminar

Estos tiempos son anteriores a la distancia con límite.

Formas en español de la [fase 3b](../fase3b1/README.md), semilla 1729 y 40 consultas, en un
servidor Intel Xeon compartido. Mediana en ms y porcentaje de distancias calculadas.
Todas las respuestas coincidieron. Los tiempos varían entre ejecuciones.

| N | Consulta | Barrido filtrado | BKT | FHFQT 16 | FQA 16 | FQA 24 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 100 000 | Radio 1 | 3,60 · 38,0 % | 0,37 · 3,2 % | 3,30 · 2,2 % | 0,18 · 1,2 % | 0,15 · 0,4 % |
| 100 000 | Radio 2 | 8,77 · 59,2 % | 2,83 · 24,9 % | 30,06 · 24,0 % | 2,01 · 21,1 % | 1,77 · 15,7 % |
| 100 000 | Radio 3 | 7,42 · 75,4 % | 6,39 · 52,2 % | 58,42 · 52,2 % | 5,08 · 51,4 % | 5,36 · 46,7 % |
| 100 000 | 10 vecinos | 7,78 · 71,2 % | 3,67 · 33,1 % | 38,76 · 33,8 % | 3,05 · 33,2 % | 2,80 · 28,0 % |
| 1 000 000 | Radio 1 | 40,0 · 36,7 % | 1,93 · 1,5 % | — | 1,87 · 1,0 % | 1,48 · 0,3 % |
| 1 000 000 | Radio 2 | 54,3 · 57,0 % | 19,8 · 16,8 % | — | 22,6 · 19,3 % | 21,8 · 13,3 % |
| 1 000 000 | Radio 3 | 64,6 · 72,6 % | 48,9 · 40,4 % | — | 53,9 · 52,9 % | 54,1 · 48,9 % |
| 1 000 000 | 10 vecinos | 52,6 · 56,7 % | 8,2 · 8,8 % | — | 6,2 · 11,2 % | 4,9 · 7,6 % |

Con 100 000 formas el FQA fue entre 11 y 19 veces más rápido que el FHFQT de la misma altura y ocupó
6 MiB en vez de 50. Con un millón compite con el BKT: gana en radio 1 y k vecinos y
queda algo detrás en radio 2 y 3. Construirlo con altura 24 y un millón de formas tardó 2,7 s.
La [fase 3b.3](../fase3b3/README.md) lo mide en el equipo de referencia.

## Lecturas

- Chávez, Navarro, Baeza-Yates y Marroquín, [Searching in Metric Spaces](https://users.dcc.uchile.cl/~gnavarro/ps/acmcs01.2.pdf), sección 5.1.1.4.
