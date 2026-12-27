# Fase 3b.6 · ¿Cuándo conviene construir un índice?

Casi siempre que se vayan a hacer más de unas 100 consultas. Antes, el [barrido filtrado](../fase1/README.md) termina
primero porque no construye nada. Después, el [FQT](../fase2b/README.md) con hojas de 64 palabras es el índice exacto que
antes se paga, con 10 000, 100 000 y un millón de formas.

## Qué elegir

| Situación | Método |
| --- | --- |
| Menos de unas 50 consultas, o sin memoria para un índice | Barrido filtrado |
| Desde unas 100 consultas, con resultados completos | FQT 64 |
| Miles de consultas de radio 1 | FQA 24, por poca diferencia y no en todos los casos |
| Miles de consultas de radio 3, si se acepta perder cerca de 15 % de los resultados | [Permutantes con índice invertido](../fase3b3/permutantes.md) |

El BKT nunca fue el más barato en estas pruebas.

## Cuántas consultas pagan la construcción

Primera cantidad de consultas en que construir y buscar cuesta menos que el barrido filtrado. El guion
indica que no se paga, porque el índice tarda más por consulta.

| Consulta, un millón de formas | BKT | FQA 24 | FQT 64 |
| --- | ---: | ---: | ---: |
| es, radio 1 | 202 | 139 | **106** |
| es, radio 2 | 339 | 227 | **95** |
| es, radio 3 | – | 2 153 | **105** |
| es, 10 vecinos | 254 | 134 | **99** |
| en, radio 1 | 216 | 136 | **105** |
| en, radio 2 | 357 | 237 | **155** |
| en, radio 3 | – | – | **510** |
| en, 10 vecinos | 262 | 125 | **103** |

- **El tamaño casi no cambia el punto de equilibrio.** El FQT 64 se paga en 50 a 100 consultas con 10 000 formas y en
  63 a 114 con 100 000. Construir y barrer crecen casi en la misma proporción.
- **El 510 es dudoso.** Con radio 3 las medias se parecen, y un cambio pequeño en el tiempo mueve mucho el punto de
  equilibrio. En ese caso el FQT tardó 35,9 ms, y sus medianas en el [Apple M2 Pro](../fase3b3/fqt.md) fueron de 25,0.
- **El FQA 24 supera al FQT después.** Con radio 1 y un millón de formas en español lo hace desde 2 512 consultas, y en inglés
  no lo hace.

## Memoria

Con un millón de formas, el FQT 64 ocupa 71 a 73 MiB, el FQA 24 69 a 70, el BKT 76 a 78 y el invertido 99 a 101. El barrido
filtrado no añade nada al vocabulario. Las diferencias entre los índices exactos son pequeñas y no deciden la elección.

## Cuándo aproximar

Construir el índice invertido tarda entre 84 y 112 s con un millón de formas, unas 50 a 70 veces más que el FQT 64. Aquí
verifica 50 000 candidatos por consulta.

| Consulta, un millón de formas | Recall | Consultas para superar al FQT 64 |
| --- | ---: | ---: |
| es, radio 3 | 86 % | 7 138 |
| en, radio 3 | 86 % | 3 815 |
| es, radio 2 | 97 % | nunca |
| en, radio 2 | 97 % | 42 112 |
| es, 10 vecinos | 99,6 % | nunca |
| en, 10 vecinos | 99,6 % | 44 053 |

Solo se justifica con radio 3, con muchas consultas y si perder resultados es aceptable. Con menos candidatos responde antes
y pierde más, como muestra la [fase 3b.3](../fase3b3/permutantes.md). Ese caso no se midió aquí.

## Cómo se midió

El costo total de Q consultas es la construcción más Q por el tiempo medio. Se usa la media y no la mediana
porque las consultas lentas también se pagan. No incluye leer el archivo, que es igual para todos.

- 100 consultas por idioma y semilla, con las semillas 1729 a 1731 para el orden. El invertido usa solo la primera.
- Las respuestas exactas coincidieron con las del barrido completo.
- Se ejecutó desde una copia limpia del [código de la medición](https://github.com/marting07/information-retrieval/commit/e7f115205690d9faa8bb3761330a8e415faf99b8),
  en un servidor compartido y con los dos idiomas a la vez.

Los tiempos del servidor varían entre corridas, así que los puntos de equilibrio son órdenes de magnitud, no cifras
exactas. Falta repetirlos en el Apple M2 Pro. Tampoco se midió insertar palabras nuevas, que podría favorecer al BKT.

La [tabla completa](resultados.md) incluye los tres tamaños.

```sh
python3 -B -m laboratorio.amortizar ./target/release/proximidad CORPUS docs/fase3b6/resultados.md
```
