# Fase 3b.3 · ¿Qué método exacto conviene a escala?

El [estudio anterior](../fase3b2/README.md) comparó el barrido con un árbol BK que dispersaba
sus datos en memoria. Aquí se repite la matriz con el árbol corregido y tres rivales más.

| Método | Opción del motor | Qué descarta |
| --- | --- | --- |
| Barrido | ninguna | Nada. Es la referencia de exactitud. |
| [Barrido filtrado](../fase1/README.md) | `--filtrado` | Palabras cuya longitud difiere más que el radio. |
| [BKT](../fase2a/README.md) | `--bkt` | Ramas, por distancia al nodo. |
| [FQA](../fase2d/README.md) 16 y 24 | `--fqa 16`, `--fqa 24` | Tramos, por distancia a 16 o 24 pivotes. |

El FHFQT se omite porque el FQA contiene la misma información y fue más rápido. FQT y
permutantes quedan para otra entrega. Los permutantes son aproximados y necesitan medir recall.

**Estado.** El programa está listo y falta ejecutar la matriz completa.

## Medición previa

Un millón de formas, semilla 1729, 100 consultas por idioma y tres repeticiones con el
orden alternado, en Apple M2 Pro con 16 GiB, macOS 26.5.2 y Rust 1.100.1. Cada celda da la mediana
en ms y el porcentaje medio de distancias. El barrido calcula siempre el 100 %.

| Consulta | Barrido | Filtrado | BKT | FQA 16 | FQA 24 |
| --- | ---: | ---: | ---: | ---: | ---: |
| es, radio 1 | 61,6 | 24,5 · 36,4 | 1,23 · 1,48 | 0,892 · 0,918 | **0,730** · 0,239 |
| es, radio 2 | 61,5 | 35,8 · 56,6 | 13,7 · 16,8 | 13,7 · 20,0 | **12,8** · 13,9 |
| es, radio 3 | 61,7 | 44,0 · 72,3 | **35,0** · 40,9 | 36,4 · 54,2 | 37,3 · 49,7 |
| es, 1 vecino | 61,7 | 18,1 · 32,9 | 0,137 · 0,776 | 0,095 · 0,616 | **0,094** · 0,229 |
| es, 5 vecinos | 61,9 | 30,7 · 48,6 | 1,44 · 4,46 | 1,50 · 4,71 | **1,16** · 2,64 |
| es, 10 vecinos | 61,9 | 35,9 · 55,0 | **1,91** · 7,93 | 2,59 · 9,65 | 2,10 · 6,61 |
| en, radio 1 | 58,4 | 27,4 · 40,5 | 1,74 · 1,96 | 1,53 · 1,75 | **1,03** · 0,417 |
| en, radio 2 | 58,6 | 38,3 · 61,8 | 17,2 · 20,7 | 19,3 · 29,5 | **15,5** · 18,7 |
| en, radio 3 | 58,6 | 45,6 · 77,1 | **39,3** · 46,6 | 42,2 · 64,7 | **39,3** · 54,9 |
| en, 1 vecino | 58,8 | 21,1 · 37,8 | 0,190 · 1,02 | 0,158 · 1,02 | **0,137** · 0,385 |
| en, 5 vecinos | 58,4 | 34,8 · 54,5 | 1,95 · 6,24 | 2,45 · 9,12 | **1,83** · 5,59 |
| en, 10 vecinos | 59,0 | 39,5 · 61,5 | 9,06 · 11,7 | 9,82 · 17,4 | **7,50** · 11,4 |

Todos los métodos devolvieron los mismos vecinos y distancias. Cada índice superó a
ambos barridos en las doce combinaciones, y también en las doce de 100 000 formas.
Con radio 3 la ventaja sobre el barrido filtrado se reduce a entre 14 y 21 %.

El recorrido por prioridad bajó la mediana del BKT con 10 vecinos de 8,38 a 1,91 ms en español
y de 13,0 a 9,06 en inglés. Con un vecino subió unas centésimas, mientras el p95 bajó de 8,0 a
2,0 ms en español y de 3,1 a 2,5 en inglés.

Construir para un millón de formas tardó cerca de 1,5 s con BKT, 1,2 con FQA 16 y entre 1,7 y 2,0
con FQA 24. Los índices ocuparon entre 61 y 78 MiB.

## Protocolo

Se conservan los tamaños, idiomas, semillas, consultas, repeticiones y controles de la
[fase 3b.2](../fase3b2/README.md#diseño-experimental). Son 5 600 bloques. Cambia lo siguiente.

- Cada bloque ejecuta los cinco métodos con las mismas entradas y se guarda solo si
  todos coinciden con el barrido.
- El método que empieza rota con el número de bloque, de modo que cada uno ocupa todas
  las posiciones.
- La amortización compara con el más rápido de los dos barridos.
- La firma del protocolo es otra y rechaza las bases del estudio anterior.

```sh
cargo build --release --locked --offline
python3 -B -m laboratorio.escala ./target/release/proximidad ../corpus-3b ../escala/metodos-piloto.sqlite --perfil piloto --informe results/metodos-piloto
python3 -B -m laboratorio.escala ./target/release/proximidad ../corpus-3b ../escala/metodos.sqlite --informe results/metodos
```

La segunda medición puede tardar cerca de un día. Repite la misma orden para continuar
desde el último bloque confirmado.

## Límites

- La medición previa usa una semilla y pocas consultas. No sustituye a la matriz.
- El barrido filtrado calcula completa cada distancia que no descarta. Cortar el cálculo al
  superar el radio podría reducir la ventaja de los índices, sobre todo con radio 3.
- El FQA depende de los pivotes, que son las primeras formas de cada muestra barajada.
