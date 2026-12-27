# Fase 3b.3 · ¿Conviene aproximar con permutantes?

Depende de cómo se recorran. El [índice de la fase 3](../fase3/README.md) compara la consulta con la permutación de
todas las palabras y pierde contra los índices exactos. Con un **índice invertido**, que solo recorre las listas
de las referencias cercanas, gana desde radio 2 si se acepta perder algunos vecinos.

## Resultados

Medianas en ms con un millón de formas. «Mejor exacto» es el más rápido entre barrido filtrado, BKT y FQA 24.
Cada celda aproximada da el recall y la mediana. El completo usa 64 referencias y el invertido 1024. B es el número de candidatos.

| Consulta | Mejor exacto | Completo, B 10 000 | Invertido, B 10 000 | Invertido, B 50 000 |
| --- | ---: | ---: | ---: | ---: |
| es, radio 1 | 0,98 | 99 % · 45,5 | 98 % · 4,33 | 99,8 % · 8,93 |
| es, radio 2 | 15,4 | 88 % · 50,0 | 88 % · 5,29 | 97 % · 12,8 |
| es, radio 3 | 37,1 | 65 % · 52,9 | 64 % · 7,05 | 86 % · 16,6 |
| es, 10 vecinos | 3,32 | 97 % · 51,2 | 97 % · 5,96 | 99,6 % · 13,9 |
| en, radio 1 | 1,52 | 99 % · 45,8 | 98 % · 4,12 | 99,9 % · 9,08 |
| en, radio 2 | 18,8 | 87 % · 46,4 | 87 % · 5,59 | 97 % · 10,9 |
| en, radio 3 | 44,3 | 64 % · 50,8 | 64 % · 6,25 | 86 % · 13,7 |
| en, 10 vecinos | 11,6 | 95 % · 53,4 | 96 % · 6,27 | 99,6 % · 10,9 |

- **Radio 2.** El invertido encuentra 97 % en 11 a 13 ms, frente a 15 a 19 ms del mejor exacto. Con 88 % baja a 5 o 6 ms.
- **Radio 3.** Encuentra 86 % en 14 a 17 ms, frente a 37 a 44 ms. Es donde más gana y donde los índices exactos descartan menos.
- **Radio 1.** No conviene. El FQA 24 lo encuentra todo en 1 a 1,5 ms.
- **10 vecinos.** En español gana el exacto. En inglés gana el invertido, pero los tiempos exactos variaron entre 8 y 12 ms
  de una corrida a otra, así que la ventaja es menos segura.
- **Completo contra invertido.** Con los mismos candidatos encuentran casi lo mismo, pero el invertido es entre 5 y 11 veces más rápido.

Las tablas completas están en [100 000 formas](permutantes-100k.md) y [un millón](permutantes-1m.md).

Estas comparaciones son anteriores al [FQT a escala](fqt.md), que mejora al mejor exacto en radio 2 y 3. La
[fase 3b.6](../fase3b6/README.md) añade el costo de construir y reduce los casos en que conviene aproximar.

## Cómo funciona el índice invertido

1. Se eligen M referencias. Cada palabra guarda solo sus K más cercanas, no la permutación completa.
2. Cada referencia tiene la lista de palabras que la eligieron.
3. La consulta busca sus K referencias, recorre esas K listas y cuenta cuántas comparte con cada palabra.
4. Se verifican con la distancia real las B palabras que más comparten.

Con M = 1024, K = 16 y un millón de formas hay 16 millones de entradas, y la consulta recorre unas pocas listas en
vez de comparar 64 millones de posiciones. Con B igual al vocabulario devuelve la lista exacta.

```sh
printf 'palo\n' | python3 -B -m laboratorio.buscar --invertido 4 2 3 ./target/debug/proximidad ejemplos/animales.txt knn 3
```

## Qué dicen los artículos

- La idea de predecir la cercanía con permutaciones es de la [tesis doctoral de Karina Figueroa](https://repositorio.uchile.cl/handle/2250/102909)
  (Universidad de Chile, 2007), dirigida por Gonzalo Navarro y Edgar Chávez. El
  [artículo de Chávez, Figueroa y Navarro](https://users.dcc.uchile.cl/~gnavarro/ps/tpami07.pdf) mide sobre todo
  distancias calculadas y deja abierto que el tiempo siga siendo proporcional al tamaño de la base.
- Téllez, Chávez y Camarena-Ibarrola reducen cada referencia a un bit en
  [A Brief Index for Proximity Searching](https://rd.springer.com/chapter/10.1007%252F978-3-642-10268-4_62).
- Téllez, Chávez y Navarro guardan solo las referencias cercanas en un índice invertido, en
  [Succinct Nearest Neighbor Search](https://users.dcc.uchile.cl/~gnavarro/ps/sisap11.pdf). Es la variante que se implementa aquí, sin compresión.
- [Naidan, Boytsov y Nyberg](https://arxiv.org/pdf/1506.03163) concluyen que comparar todas las permutaciones apenas
  mejora el barrido cuando la distancia es barata. La distancia entre palabras cortas lo es.

Nuestro índice completo sigue el método original en las referencias, la Rho de Spearman y la verificación. Lo que faltaba era evitar el recorrido completo.

## Dos medidas de calidad

- **Recall.** Proporción de la respuesta exacta que se recupera, por identificador.
- **Igual de cerca.** Proporción de vecinos que no están más lejos que el peor de la respuesta exacta.

En radio coinciden. En 10 vecinos muchas palabras empatan en la última distancia, y devolver otra igual de cercana
baja el recall sin empeorar la respuesta.

## Cambios en el índice completo

- Cada posición ocupa 1 byte en lugar de 8, con un máximo de 256 referencias. Con 100 000 formas y 64 referencias la
  mediana bajó entre 2 y 8 veces, sin cambiar los resultados.
- Los candidatos se verifican con la [distancia con límite](../fase1/README.md#distancia-con-límite), igual que en los índices exactos.

- Los candidatos se eligen con un histograma de puntajes en lugar de un montículo. Se eligen las mismas líneas.
  Con un millón de formas, 64 referencias y los dos motores en el mismo Apple M2 Pro, mediana en ms:

| Consulta | B | Recall | Montículo | Histograma |
| --- | ---: | ---: | ---: | ---: |
| es, 5 vecinos | 1 000 | 92,4 % | 6,86 | 6,63 |
| es, 5 vecinos | 5 000 | 97,4 % | 9,55 | 7,63 |
| es, 5 vecinos | 50 000 | 99,4 % | 33,56 | 12,50 |
| es, radio 2 | 1 000 | 65,7 % | 7,12 | 6,79 |
| es, radio 2 | 5 000 | 82,8 % | 10,04 | 7,89 |
| es, radio 2 | 50 000 | 95,9 % | 37,14 | 13,31 |
| en, 5 vecinos | 1 000 | 89,4 % | 6,94 | 6,58 |
| en, 5 vecinos | 5 000 | 94,8 % | 9,53 | 7,57 |
| en, 5 vecinos | 50 000 | 98,6 % | 33,85 | 12,59 |
| en, radio 2 | 1 000 | 64,4 % | 7,06 | 6,69 |
| en, radio 2 | 5 000 | 81,1 % | 10,10 | 7,58 |
| en, radio 2 | 50 000 | 94,6 % | 36,68 | 13,36 |

Con ese cambio el invertido conserva la ventaja, pero menor. En el mismo equipo, español y radio 2, tarda 4,72 ms
frente a 8,82 con 10 000 candidatos y 7,84 frente a 13,6 con 50 000. Construirlo tarda 87 segundos frente a 8.
Son una semilla, 100 consultas y una repetición.

## Cómo se midió

100 consultas por idioma de la fase 3b.2, semilla 1729 y ocho consultas de calentamiento. Los métodos exactos
coincidieron con el barrido en todas. Las referencias son las primeras palabras de la muestra barajada.

```sh
cargo build --release --locked --offline
python3 -B -m laboratorio.permutantes_escala ./target/release/proximidad ../corpus-3b results/permutantes-100k.md --formas 100000
python3 -B -m laboratorio.permutantes_escala ./target/release/proximidad ../corpus-3b results/permutantes.md --referencias 64 --candidatos 10 50
```

La segunda orden tarda cerca de media hora, casi toda en construir índices.

## Límites

- **Construir cuesta.** Con un millón de formas y 1024 referencias tardó 101 segundos, frente a uno o dos en los
  índices exactos, y ocupa 101 MiB. Solo compensa si el índice atiende muchas consultas.
- Los tiempos son de un servidor compartido, con los dos idiomas a la vez y una repetición. Sirven para comparar entre sí
  los métodos de esta página, no con los del [equipo de referencia](README.md). El recall no depende del equipo.
- M y K se eligieron con estas mismas consultas en un prototipo. Falta confirmarlos con otras consultas y semillas.
- Las tablas de esta página son anteriores a la selección por histograma y muestran al índice completo más lento de lo que es ahora.
- De la tesis se consultaron la ficha y el resumen, no el texto completo.
