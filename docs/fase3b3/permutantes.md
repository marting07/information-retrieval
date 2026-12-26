# Fase 3b.3 · ¿Conviene aproximar con permutantes?

Para buscar palabras, no. Con un millón de formas un método exacto fue más rápido en 24 de los 32 casos de la
tabla. En los otros 8 los [permutantes](../fase3/README.md) omitieron cerca de la mitad de los vecinos o más.

## Resultados

Medianas en ms con un millón de formas. «Mejor exacto» es el más rápido entre barrido filtrado, BKT y FQA 24.
Cada celda de permutantes da el recall y la mediana. P es el número de referencias y B el de candidatos.

| Consulta | Mejor exacto | P 16, B 1 000 | P 16, B 10 000 | P 64, B 1 000 | P 64, B 10 000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| es, radio 1 | 0,93 | 50 % · 10,1 | 78 % · 15,6 | 95 % · 37,9 | 99 % · 44,0 |
| es, radio 2 | 15,5 | 24 % · 8,3 | 52 % · 16,3 | 66 % · 40,6 | 88 % · 46,2 |
| es, radio 3 | 34,8 | 10 % · 12,3 | 31 % · 19,2 | 32 % · 42,6 | 65 % · 48,7 |
| es, 10 vecinos | 2,71 | 45 % · 9,8 | 73 % · 17,2 | 89 % · 47,0 | 97 % · 46,9 |
| en, radio 1 | 1,34 | 47 % · 11,3 | 76 % · 17,3 | 91 % · 45,3 | 99 % · 50,5 |
| en, radio 2 | 17,2 | 24 % · 10,0 | 51 % · 17,1 | 64 % · 40,2 | 87 % · 51,7 |
| en, radio 3 | 35,6 | 10 % · 9,8 | 30 % · 18,0 | 33 % · 40,5 | 64 % · 46,3 |
| en, 10 vecinos | 7,91 | 43 % · 6,5 | 69 % · 16,3 | 85 % · 35,4 | 95 % · 44,0 |

Con 100 000 formas la diferencia es menor. La [tabla completa](permutantes-100k.md) incluye también 128 referencias
y el doble criterio de calidad que se explica abajo.

## Por qué pierden aquí

Los permutantes ahorran distancias, no comparaciones. Con 64 referencias y 10 000 candidatos calculan
cerca de 1 % de las distancias y encuentran 88 % de los vecinos en radio 2 en español. El FQA 24 calcula
[cerca de 14 %](README.md#medición-previa) para encontrarlos todos. En distancias ganan con claridad.

Pero cada consulta compara su permutación con la de todas las formas. Con 64 referencias, eso cuesta por palabra
casi lo mismo que una distancia de Levenshtein [con límite](../fase1/README.md#distancia-con-límite).
[Chávez, Figueroa y Navarro](https://users.dcc.uchile.cl/~gnavarro/ps/tpami07.pdf) proponen el método para distancias
caras. Entre palabras cortas la distancia es barata. Entre documentos o imágenes el balance puede cambiar.

## Dos medidas de calidad

- **Recall.** Proporción de la respuesta exacta que se recupera, por identificador.
- **Igual de cerca.** Proporción de vecinos que no están más lejos que el peor de la respuesta exacta.

En radio coinciden. En 10 vecinos muchas palabras empatan en la última distancia, y devolver otra igual de cercana
baja el recall sin empeorar la respuesta. Con un millón, 16 referencias y 10 000 candidatos, el recall en
español es 73 %, pero 95 % de los vecinos están igual de cerca.

## Cambios en el motor

- Cada posición ocupa 1 byte en lugar de 8, con un máximo de 256 referencias. Con 100 000 formas y 64 referencias la
  mediana bajó entre 2 y 8 veces, sin cambiar los resultados.
- Los candidatos se verifican con la distancia con límite, igual que en los índices exactos.

## Cómo se midió

100 consultas por idioma de la fase 3b.2, semilla 1729 y ocho consultas de calentamiento. Los métodos exactos
coincidieron con el barrido en todas. Las referencias son las primeras palabras de la muestra barajada.

```sh
cargo build --release --locked --offline
python3 -B -m laboratorio.permutantes_escala ./target/release/proximidad ../corpus-3b results/permutantes-100k.md --formas 100000
python3 -B -m laboratorio.permutantes_escala ./target/release/proximidad ../corpus-3b results/permutantes.md --referencias 16 64
```

La primera orden tarda unos dos minutos y la segunda cerca de once.

## Límites

- Los tiempos son de un servidor compartido, con una sola repetición. Sirven para comparar entre sí los métodos de esta página,
  no con los del [equipo de referencia](README.md). El recall no depende del equipo.
- Una semilla y un orden de referencias. No se probaron formas de elegir mejores referencias.
- No se midió con otras distancias, que es donde el método podría compensar.
