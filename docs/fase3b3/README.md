# Fase 3b.3 · ¿Qué método exacto conviene a escala?

El [estudio anterior](../fase3b2/README.md) comparó el barrido con un árbol BK que dispersaba
sus datos en memoria. Aquí se repite la matriz con el árbol corregido y tres rivales más.

| Método | Opción del motor | Qué descarta |
| --- | --- | --- |
| Barrido | ninguna | Nada. Es la referencia de exactitud. |
| [Barrido filtrado](../fase1/README.md) | `--filtrado` | Palabras cuya longitud difiere más que el radio. |
| [BKT](../fase2a/README.md) | `--bkt` | Ramas, por distancia al nodo. |
| [FQA](../fase2d/README.md) 16 y 24 | `--fqa 16`, `--fqa 24` | Tramos, por distancia a 16 o 24 pivotes. |

El FHFQT se omite porque el FQA contiene la misma información y fue más rápido. El
[FQT](fqt.md) se midió después, aparte, y ganó con radio 2 y 3. Los permutantes son
aproximados y se miden [aparte](permutantes.md).

## Resultados

La matriz terminó el 26 de diciembre de 2026 con 5 600 bloques y sin errores. Cada respuesta coincidió
con la del barrido. La [tabla completa](resultados.md) tiene las 112 combinaciones de tamaño,
idioma y consulta. Medianas en ms para un millón de formas, con la menor en negritas.

| Consulta | Barrido | Filtrado | BKT | FQA 16 | FQA 24 |
| --- | ---: | ---: | ---: | ---: | ---: |
| es, radio 1 | 61,5 | 24,4 | 1,45 | 1,08 | **0,84** |
| es, radio 2 | 61,6 | 35,9 | 16,0 | 16,4 | **13,5** |
| es, radio 3 | 61,6 | 44,1 | 37,5 | 38,7 | **37,0** |
| es, 5 vecinos | 61,9 | 32,3 | 1,67 | 1,70 | **1,39** |
| es, 10 vecinos | 61,8 | 36,9 | **2,12** | 3,63 | 3,05 |
| en, radio 1 | 58,0 | 27,3 | 1,68 | 1,48 | **1,10** |
| en, radio 2 | 57,7 | 38,4 | 17,5 | 18,9 | **15,7** |
| en, radio 3 | 58,2 | 45,7 | 38,8 | 39,8 | **38,7** |
| en, 5 vecinos | 58,0 | 32,0 | 1,92 | 2,34 | **1,82** |
| en, 10 vecinos | 58,0 | 36,1 | **2,47** | 4,69 | 3,85 |

Este es el número de combinaciones en que cada método fue el más rápido.

| Medida | Barrido | Filtrado | BKT | FQA 16 | FQA 24 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mediana | 0 | 0 | 44 | 6 | 62 |
| p95 | 0 | 1 | 95 | 0 | 16 |

- **Los índices compensan.** Los tres tuvieron menor mediana que ambos barridos en las 112
  combinaciones. En p95, algún índice pierde contra el barrido filtrado en 10, todas con
  50 000 formas o menos.
- **FQA 24 suele ganar en la consulta típica y BKT en las lentas.** Con un millón de formas,
  BKT tiene el menor p95 en las 16 combinaciones.
- **Con radio 3 la ventaja es corta.** Con un millón de formas, el mejor índice tarda entre 15 y
  16 % menos que el barrido filtrado.
- **El tiempo sigue creciendo con N.** De 100 000 a un millón de formas, con radio 2 y 3 los
  índices crecen casi en proporción a N, con exponentes entre 0,90 y 1,02. Con radio 1 el
  exponente va de 0,72 a 0,86. Con 10 vecinos la mediana no crece de forma pareja, así que
  esos dos puntos no bastan para describirla.
- **Construir se paga pronto.** Con un millón de formas construir tarda cerca de 1,5 s con BKT,
  1,1 a 1,3 con FQA 16 y 1,7 a 1,9 con FQA 24. Se amortiza en 43 a 88 consultas con radio 1 y 2 o
  vecinos, y en 132 a 259 con radio 0 y 3. Los índices ocupan entre 61 y 78 MiB.

El orden de inserción importa. El método ganador cambia entre semillas en 44 de las 112
combinaciones. La razón entre la mayor y la menor mediana por semilla es típicamente de 1,13 a
1,16 en los índices, y llega a 4,45 en el BKT con un vecino. En los barridos es menor que 1,07.

## Cómo se midió

Apple M2 Pro con 16 GiB, macOS 26.5.2, Rust 1.100.1 y Python 3.11.4, con el
[código de la medición](https://github.com/marting07/information-retrieval/commit/147cb77b4b7c6bb2172c5fb7bc43854893a2280d).

Los resultados unen dos corridas. En la primera, el equipo pasó parte del tiempo con batería y
modo de bajo consumo, y los barridos tardaron cerca de 28 % más. La base no guarda la
hora de cada bloque, así que se reconstruyó con las duraciones y el registro de energía. Se conservaron
los 1 419 bloques medidos con corriente y se repitieron los 4 181 restantes, 3 258 medidos con batería
y 923 dudosos. La repetición se hizo con corriente y sin pausas.

- Antes de repetir se midieron de nuevo 20 bloques conservados. Las medianas de ambos barridos
  cambiaron menos de 1 %.
- Los conteos de distancias coinciden entre las dos corridas en los 5 600 bloques.
- Con las mismas consultas, la razón entre bloques nuevos y conservados tiene mediana entre 0,98
  y 1,00 en los barridos. Con 500 000 formas los nuevos fueron cerca de 2 % más rápidos.

## Con la distancia con límite

Los resultados anteriores calculan completa cada distancia que no se descarta. El motor actual
[abandona el cálculo](../fase1/README.md#distancia-con-límite) al saber que supera el radio. Se
repitió una parte de la matriz con ambos motores en el mismo equipo, con corriente.
Medianas en ms para un millón de formas, antes y ahora.

| Consulta | Filtrado | BKT | FQA 24 | FQA 16, ahora |
| --- | ---: | ---: | ---: | ---: |
| es, radio 1 | 24,4 · 9,51 | 1,45 · 1,31 | 0,751 · **0,675** | 0,716 |
| es, radio 2 | 35,8 · 18,6 | 16,0 · 13,8 | 12,9 · **9,79** | 9,87 |
| es, radio 3 | 44,1 · 31,3 | 37,4 · 33,1 | 37,2 · 29,5 | **28,6** |
| es, 5 vecinos | 30,8 · 13,9 | 1,70 · 1,56 | 1,31 · **1,14** | 1,16 |
| es, 10 vecinos | 35,9 · 17,9 | 1,99 · **1,86** | 2,50 · 2,02 | 2,01 |
| en, radio 1 | 27,4 · 10,2 | 1,77 · 1,62 | 1,16 · **1,00** | 1,07 |
| en, radio 2 | 38,4 · 19,0 | 18,2 · 15,4 | 16,4 · **12,2** | 13,5 |
| en, radio 3 | 45,7 · 32,2 | 39,8 · 35,2 | 39,8 · 32,7 | **32,1** |
| en, 5 vecinos | 34,5 · 15,9 | 1,99 · 1,81 | 1,84 · **1,53** | 1,67 |
| en, 10 vecinos | 39,4 · 20,1 | 11,5 · 8,50 | 7,30 · **5,02** | 5,46 |

- **El barrido filtrado es el que más mejora.** Su mediana baja entre 26 y 63 % en las 20 combinaciones
  medidas, frente a 7 a 31 % en FQA 24 y 7 a 26 % en BKT.
- **Con radio 3 y un millón de formas, estos índices casi no aportan.** El mejor tarda 8,6 % menos que el
  barrido filtrado en español, y en inglés empatan con 0,5 %. En p95 gana el barrido filtrado en ambos idiomas. La
  [fase 3b.4](../fase3b4/README.md) explica por qué los índices descartan poco con ese radio. Medido aparte, el
  [FQT](fqt.md) tarda entre 23 y 26 % menos que el barrido filtrado.
- **Con radio 1 y 2, y con 5 o 10 vecinos, los índices conservan su ventaja en la mediana.** Con radio 1 el mejor es
  entre 10 y 14 veces más rápido que el barrido filtrado, y con radio 2 cerca de 1,6 a 1,9 veces.

Son 100 consultas por idioma y dos repeticiones, con las semillas 1729 a 1731 para un millón de
formas y 1729 para 100 000. Todas las respuestas coincidieron con las del barrido, y los conteos de distancias de filtrado,
BKT y FQA 24 no cambiaron entre motores. Entre repeticiones, los tiempos variaron hasta 9 %, así que las diferencias
de pocos puntos no son concluyentes. FQA 16 no se midió con el motor anterior. Se compararon el
[motor anterior](https://github.com/marting07/information-retrieval/commit/ac0d0aa9e5469e6b3b52a0a74e4467dd03a998f8) y el
[actual](https://github.com/marting07/information-retrieval/commit/09f91cbdb96ffd7886e1bcab343e388a8a26d2b4).

## Medición previa

Se hizo antes de la matriz y no forma parte de ella. Un millón de formas, semilla 1729, 100 consultas por idioma y tres repeticiones con el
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

La segunda medición puede tardar cerca de un día. Mantén el equipo conectado a la corriente, porque
el programa no detecta los cambios de energía. Repite la misma orden para continuar
desde el último bloque confirmado.

## Límites

- Un solo equipo y dos vocabularios de subtítulos. Las consultas son palabras de 6 a 12 letras o una
  omisión, tomadas de las 10 000 formas más frecuentes.
- La clasificación de los bloques conservados se basa en horas reconstruidas, no registradas.
- La matriz de 5 600 bloques se midió antes de la [distancia con límite](#con-la-distancia-con-límite). Con
  el motor actual los tiempos son menores y la ventaja con radio 3 casi desaparece.
- El FQA depende de los pivotes, que son las primeras formas de cada muestra barajada.
