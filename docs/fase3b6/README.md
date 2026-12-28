# Fase 3b.6 · ¿Cuándo conviene construir un índice?

Casi siempre que se vayan a hacer más de unas 120 consultas. Antes, el [barrido filtrado](../fase1/README.md) termina
primero porque no construye nada. Después, el [FQT](../fase2b/README.md) con hojas de 64 palabras es el índice exacto que
antes se paga, con 10 000, 100 000 y un millón de formas.

## Qué elegir

| Situación | Método |
| --- | --- |
| Menos de unas 40 consultas, o sin memoria para un índice | Barrido filtrado |
| Desde unas 120 consultas, con resultados completos | FQT 64 |
| Miles de consultas de radio 1 | FQA 24, por poca diferencia y no en todos los casos |
| Desde unas 500 consultas de radio 3, si se acepta perder cerca de 15 % de los resultados | [Permutantes completos](../fase3b3/permutantes.md) |
| Lo mismo, con más de unas 15 000 consultas | [Permutantes con índice invertido](../fase3b3/permutantes.md) |

Entre 40 y 120 consultas depende del radio y del tamaño. El BKT nunca fue el más barato en estas pruebas.

## Cuántas consultas pagan la construcción

Primera cantidad de consultas en que construir y buscar cuesta menos que el barrido filtrado. El guion
indica que no se paga, porque el índice tarda más por consulta.

| Consulta, un millón de formas | BKT | FQA 24 | FQT 64 |
| --- | ---: | ---: | ---: |
| es, radio 1 | 204 | 227 | **120** |
| es, radio 2 | 337 | 226 | **106** |
| es, radio 3 | – | 836 | **118** |
| es, 10 vecinos | 122 | 138 | **68** |
| en, radio 1 | 190 | 194 | **108** |
| en, radio 2 | 363 | 242 | **101** |
| en, radio 3 | – | 3 869 | **117** |
| en, 10 vecinos | 126 | 132 | **65** |

- **El tamaño cambia poco el punto de equilibrio.** El FQT 64 se paga en 41 a 99 consultas con 10 000 formas y en
  40 a 83 con 100 000. Construir y barrer crecen casi en la misma proporción.
- **El FQA 24 supera al FQT después, y solo con consultas fáciles.** Con radio 1 lo hace tras 1 400 a 5 900 consultas, salvo en inglés
  con un millón de formas, donde no lo hace.
- **Con radio 3 el FQT 64 ahorra una cuarta parte.** Tarda 22,9 ms en español y 24,1 en inglés, frente a 30,9 y 31,9 del
  barrido filtrado. El BKT tarda más que el barrido.

## Memoria

Con un millón de formas, los permutantes completos ocupan 69 MiB, el FQA 24 69 a 70, el FQT 64 71 a 73, el BKT 76 a 78 y
el invertido 99 a 101. El barrido filtrado no añade nada al vocabulario. Las diferencias entre los índices exactos son
pequeñas y no deciden la elección.

## Cuándo aproximar

Con un millón de formas, el índice completo se construye en unos 7 s y el invertido en unos 80, frente a 0,9 del FQT 64.
Ambos verifican 50 000 candidatos por consulta. El invertido responde antes, pero tarda miles de consultas en
compensar su construcción.

| Consulta, un millón de formas | Recall del completo | Supera al FQT 64 desde | Recall del invertido | Supera al FQT 64 desde |
| --- | ---: | ---: | ---: | ---: |
| es, radio 2 | 95,9 % | nunca | 97,1 % | 23 410 |
| en, radio 2 | 94,6 % | nunca | 96,9 % | 17 872 |
| es, radio 3 | 86,3 % | **560** | 86,3 % | 4 972 |
| en, radio 3 | 85,9 % | **480** | 85,9 % | 4 263 |
| es, 10 vecinos | 98,8 % | nunca | 99,6 % | nunca |
| en, 10 vecinos | 97,5 % | nunca | 99,6 % | 77 614 |

Con radio 3, el invertido supera al completo desde 16 678 consultas en español y 14 760 en inglés. Con radio 1 ninguno
supera al FQT 64. Solo se justifica aproximar si perder resultados es aceptable. Con menos candidatos se responde antes y se
pierde más, como muestra la [fase 3b.3](../fase3b3/permutantes.md). Ese caso no se midió aquí.

## Qué índices no están

- **FHFQT.** El [FQA](../fase2d/README.md) guarda la misma información en menos espacio.
- **FQA 16, FQT 16 y FQT 256.** Son los mismos índices con otro ajuste. Se comparan en la [fase 3b.3](../fase3b3/fqt.md).
- **kd-tree, MinHash y grafos.** Aquí buscan documentos y no palabras, así que sus tiempos no caben en esta tabla. El
  [explorador](../fase3b5/README.md) los muestra aparte.

## Cómo se midió

El costo total de Q consultas es la construcción más Q por el tiempo medio. Se usa la media y no la mediana
porque las consultas lentas también se pagan. No incluye leer el archivo, que es igual para todos.

- 100 consultas por idioma y semilla, con las semillas 1729 a 1731 para el orden. Los permutantes usan solo la primera.
- Las respuestas exactas coincidieron con las del barrido completo.
- Una sola corrida de 21 minutos del [código de la medición](https://github.com/marting07/information-retrieval/commit/cadd1fa5e46fc1e4d361eaf41d07ece5f37b7510)
  en un Apple M2 Pro conectado a la corriente, con macOS 26.5.2, Rust 1.100.1 y Python 3.11.4.
- No hubo otros trabajos pesados, pero sí tareas de fondo de macOS, sobre todo al final. Los tiempos de inglés con un millón de
  formas son los menos seguros.

Los puntos de equilibrio son órdenes de magnitud. Cambian con el equipo, y mucho cuando dos medias se parecen. Una corrida anterior
en un servidor compartido dio conclusiones parecidas para los índices exactos, salvo un FQT con radio 3 en inglés que se pagaba en 510 consultas
y aquí en 117. Tampoco se midió insertar palabras nuevas, que podría favorecer al BKT.

La [tabla completa](resultados.md) incluye los tres tamaños.

```sh
python3 -B -m laboratorio.amortizar ./target/release/proximidad CORPUS docs/fase3b6/resultados.md
```
