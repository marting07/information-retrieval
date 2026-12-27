# Fase 3b.3 · ¿Conviene el FQT a escala?

Sí, desde radio 2. Con un millón de formas y hojas de 64 o 256 palabras, el
[FQT](../fase2b/README.md) fue el método exacto con menor mediana en radio 2 y 3 en los dos
idiomas, aunque calcula más distancias que el BKT y el FQA.

## Resultados

Medianas en ms con un millón de formas, con la menor en negritas. El número junto al FQT es la capacidad de cada hoja.

| Consulta | Filtrado | BKT | FQA 16 | FQA 24 | FQT 16 | FQT 64 | FQT 256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| es, radio 1 | 15,1 | 1,57 | 0,98 | **0,89** | 1,18 | 1,22 | 1,50 |
| es, radio 2 | 24,5 | 16,3 | 12,1 | 12,2 | 11,2 | **10,6** | 10,7 |
| es, radio 3 | 34,2 | 38,1 | 30,8 | 32,5 | 26,3 | 24,2 | **23,7** |
| es, 5 vecinos | 19,7 | 2,45 | 1,47 | **1,43** | 1,91 | 1,91 | 2,10 |
| es, 10 vecinos | 22,7 | 3,49 | **2,41** | 2,42 | 3,02 | 2,99 | 3,15 |
| en, radio 1 | 15,6 | 1,96 | 1,45 | 1,34 | **1,27** | 1,32 | 1,66 |
| en, radio 2 | 24,0 | 19,0 | 15,9 | 15,4 | 12,6 | **11,6** | 12,0 |
| en, radio 3 | 34,8 | 41,2 | 35,9 | 35,3 | 27,7 | 25,7 | **25,5** |
| en, 5 vecinos | 21,8 | 2,87 | 2,17 | **2,14** | 2,28 | 2,58 | 2,36 |
| en, 10 vecinos | 25,1 | 10,8 | 6,79 | 6,27 | 6,65 | 6,11 | **5,93** |

- **Radio 2 y 3.** El mejor FQT tarda entre 13 y 28 % menos que el mejor de los otros índices. Con radio 3 tarda
  entre 27 y 31 % menos que el barrido filtrado, mientras que el FQA 16 en español le gana por 10 % y en inglés pierde por 3 %.
- **Radio 1 y 5 vecinos.** En español gana el FQA 24. En inglés las diferencias son de 6 %, dentro de lo que
  varían los tiempos entre corridas.
- **10 vecinos.** En español ganan los FQA y en inglés el FQT 256, con 5 % de diferencia sobre el FQA 24.
- **Consultas lentas.** En p95, el FQT gana en nueve de las diez filas. La excepción es radio 1 en español, donde gana el FQA 24.
- **Construcción y memoria.** Con hojas de 64 o 256 tarda cerca de 1,3 a 1,5 s y ocupa 69 a 73 MiB, parecido al FQA 16.

La [tabla completa](fqt-1m.md) incluye p95, distancias, construcción y memoria.

## Por qué gana calculando más distancias

Con radio 3 en español, el FQT 256 calcula la distancia al 63 % de las palabras y el FQA 24 al 49 %. Aun así tarda 27 % menos.
Con ese radio se descarta poco y cada paso adicional para descartar cuesta casi lo mismo que
una [distancia con límite](../fase1/README.md#distancia-con-límite). El FQT baja pocos niveles y después lee
cada hoja de corrido. Es una explicación compatible con los conteos, no una medición de cada parte.

También sugiere una prueba pendiente. El FQA deja de partir un tramo cuando le quedan 32 filas, y podría
ganar si se detuviera antes.

## Qué se corrigió antes de medir

La primera versión del FQT guardaba en cada hoja solo números de línea. Revisar una palabra exigía saltar por
la memoria, el mismo defecto que tuvo el [BKT](../fase2a/README.md), y cada distancia se calculaba completa.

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

Los tiempos son de un servidor compartido, con los dos idiomas midiéndose a la vez. No son comparables con los
de la [matriz](README.md), tomados en un Apple M2 Pro, y falta confirmar allí el orden de los métodos.

```sh
python3 -B -m laboratorio.fqt_escala ./target/release/proximidad CORPUS docs/fase3b3/fqt-1m.md
```
