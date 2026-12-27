# Fase 3b.3 · ¿Conviene el FQT a escala?

Sí, desde radio 2. Con un millón de formas y hojas de 64 palabras, el [FQT](../fase2b/README.md) es el
método exacto con menor mediana en radio 2 y 3 en los dos idiomas, aunque calcula más distancias que el BKT
y el FQA.

## Resultados

Medianas en ms con un millón de formas en un Apple M2 Pro, con la menor en negritas. El número junto al FQT es
la capacidad de cada hoja.

| Consulta | Filtrado | BKT | FQA 16 | FQA 24 | FQT 16 | FQT 64 | FQT 256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| es, radio 1 | 9,61 | 1,32 | 0,73 | **0,71** | 0,92 | 0,98 | 1,19 |
| es, radio 2 | 18,8 | 13,9 | 10,0 | 9,89 | 9,78 | **9,12** | 9,57 |
| es, radio 3 | 31,7 | 33,3 | 28,7 | 29,9 | 24,7 | **23,4** | 23,7 |
| es, 5 vecinos | 14,0 | 1,56 | 1,16 | **1,13** | 1,28 | 1,42 | 1,70 |
| es, 10 vecinos | 17,8 | **1,86** | 2,02 | 2,07 | 2,01 | 2,22 | 2,58 |
| en, radio 1 | 10,3 | 1,62 | 1,09 | 1,02 | **0,99** | 1,04 | 1,31 |
| en, radio 2 | 19,2 | 15,5 | 13,6 | 12,2 | 10,7 | **10,2** | 10,4 |
| en, radio 3 | 32,6 | 35,3 | 32,4 | 33,2 | 26,6 | **25,0** | 25,2 |
| en, 5 vecinos | 15,9 | 1,82 | 1,66 | 1,56 | **1,42** | 1,58 | 1,90 |
| en, 10 vecinos | 20,3 | 8,50 | 5,36 | 5,04 | **4,97** | 5,03 | 5,33 |

- **Radio 3.** El FQT 64 tarda 19 y 23 % menos que el mejor de los otros índices, en español y en inglés, y
  26 y 23 % menos que el barrido filtrado. Los otros índices mejoran al filtrado 10 % en español y empatan en inglés.
- **Radio 2.** Tarda 8 y 17 % menos que el FQA 24.
- **Radio 1 y vecinos.** En español ganan el FQA 24 y el BKT. En inglés el FQT 16 tiene la menor mediana, con
  diferencias de 1 a 9 % sobre el FQA 24. Las de pocos puntos no son concluyentes.
- **Consultas lentas.** El FQT 64 tiene mejor p95 que los otros índices en todas las filas menos radio 1 en español,
  donde gana el FQA 24 por 5 %.
- **Construcción y memoria.** El FQT 64 se construye en 0,9 s, frente a 1,7 a 1,9 del FQA 24. Ocupa 71 a 73 MiB,
  parecido al FQA 24.

La [tabla completa](fqt-1m.md) incluye p95, distancias, construcción y memoria.

## Por qué gana calculando más distancias

Con radio 3 en español, el FQT 64 calcula la distancia al 60 % de las palabras y el FQA 24 al 49 %. Aun así tarda 22 % menos.
Con ese radio se descarta poco y cada paso adicional para descartar cuesta casi lo mismo que
una [distancia con límite](../fase1/README.md#distancia-con-límite). El FQT baja pocos niveles y después lee
cada hoja de corrido. Es una explicación compatible con los conteos, no una medición de cada parte.

También sugiere una prueba pendiente. El FQA deja de partir un tramo cuando le quedan 32 filas, y podría
ganar si se detuviera antes.

## Qué se corrigió antes de medir

La primera versión del FQT guardaba en cada hoja solo números de línea. Revisar una palabra exigía saltar por
la memoria, el mismo defecto que tuvo el [BKT](../fase2a/README.md), y cada distancia se calculaba completa.

Estos tiempos son de un servidor compartido y solo se comparan entre sí.

| Mediana en ms, español, hojas de 16 | Radio 1 | Radio 2 |
| --- | ---: | ---: |
| Original | 13,1 | 162 |
| Palabras contiguas | 2,44 | 24,3 |
| Palabras contiguas y distancia con límite | 0,88 | 10,6 |

En 60 consultas por idioma, el motor original y el nuevo devolvieron los mismos vecinos y los mismos conteos de
distancias, nodos, podas y reutilizaciones. La construcción bajó de unos 4 s a 1,6 s.

## Cómo se midió

100 consultas por idioma, con las semillas 1729 a 1731 para el orden de las palabras. El orden de los métodos rota con la semilla.
Todas las respuestas coincidieron con las del barrido.

Una sola corrida de 14 minutos en un Apple M2 Pro conectado a la corriente, con macOS 26.5.2, Rust 1.100.1,
Python 3.11.4 y el [código de la medición](https://github.com/marting07/information-retrieval/commit/6e9490cae95ed664d1c10b0996ba37f3ccf95157).
Una corrida anterior en el servidor también dio al FQT la menor mediana en radio 2 y 3. Las consultas y las semillas
no son todas las de la [matriz](README.md), así que sus medianas no se comparan directamente.

```sh
python3 -B -m laboratorio.fqt_escala ./target/release/proximidad CORPUS docs/fase3b3/fqt-1m.md
```
