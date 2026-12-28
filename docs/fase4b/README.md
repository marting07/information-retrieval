# Fase 4b · Documentos parecidos a otro

¿Qué documentos se parecen a uno dado? Ahora la consulta no son unas palabras, sino un documento completo del acervo.

[Motor](../../src/documents.rs) · [Pruebas](../../tests/documents.rs) · [Medición](../../laboratorio/parecidos.py) · [Resultados](resultados.md)

## Ejemplo resuelto

```sh
printf '1\n' | ./target/debug/proximidad parecidos 3 ejemplos/documentos.txt
```

La entrada es la línea del documento. El 1 dice «Los espacios métricos permiten buscar palabras por distancia». Cada término
pesa (1 + ln tf) · ln(N / df), igual que en la [fase 4a](../fase4a/README.md#modelos), y la norma de su vector es 3,375.

| Documento | Términos en común y producto de sus pesos | Norma | Coseno |
| ---: | --- | ---: | ---: |
| 4 | espacios 0,261 + metricos 0,840 + distancia 0,840 | 3,835 | 1,940 / (3,375 × 3,835) = **0,150** |
| 2 | buscar 0,840 + por 0,840 | 4,150 | 0,120 |
| 3 | espacios 0,548 | 3,865 | 0,042 |

El 5 no comparte ningún término y no aparece. Un coseno de 1 indica los mismos términos en la misma proporción, no un texto idéntico.

## Cómo funciona

El índice invertido dice qué documentos tiene cada término. Aquí también hace falta lo contrario, así que se trasponen las
listas para saber qué términos tiene cada documento.

```text
tomar los términos del documento de consulta
para cada uno, recorrer su lista y sumar el producto de pesos a cada documento
omitir el documento de consulta, por su línea
dividir entre las normas y conservar los k mejores
    a igual coseno gana la línea menor
```

- **El propio documento no aparece**, pero una copia suya en otra línea sí, con coseno 1.
- **Vector nulo.** Un documento vacío, o cuyos términos están en todos los demás, no tiene dirección. No se parece a ninguno.
- **Costo.** O(N + E + C·k) en el peor caso, como en la fase 4a. E es mayor porque un párrafo tiene muchos más términos que una búsqueda.

## Resultados

No hay una lista de respuestas correctas, así que se usa una señal indirecta: si el párrafo encontrado es del mismo artículo.
Se consultan hasta 1 000 párrafos al azar entre los que tienen al menos otro de su artículo.

| Colección | Documentos | Artículos | El primero es del mismo artículo | p50 ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| XQuAD, español | 240 | 48 | 78,3 % | 0,006 | 0,008 |
| XQuAD, inglés | 240 | 48 | 79,6 % | 0,006 | 0,008 |
| SQuAD, inglés | 20 958 | 490 | 73,2 % | 0,209 | 0,275 |
| MessIRve, español | 160 364 | 84 258 | 21,0 % | 1,21 | 1,69 |

- **El 21 % de MessIRve no significa 79 % de errores.** Su acervo cubre muchos artículos cercanos. Para un párrafo sobre los
  motores de un automóvil, los primeros resultados son los motores de otros modelos. Es parecido, aunque cuenta como fallo.
- **Cuesta el doble que buscar unas palabras.** En MessIRve la mediana es 1,21 ms, frente a 0,58 con TF-IDF en la fase 4a, aunque
  recorre 1,3 millones de entradas y toca casi todos los documentos.
- **Los logaritmos dominaban el tiempo.** La primera versión calculaba uno por entrada y tardaba 9,9 ms en un servidor. Con una
  tabla por término y los documentos recorridos en orden bajó a 2,2 ms allí mismo, con los mismos resultados.

## Cómo se midió

Usa las [colecciones de la fase 4a](../fase4a/README.md#cómo-se-midió), con semilla 1729. Los tiempos son la [mediana de tres rondas](../fase4a/README.md#cómo-se-midió)
en un Apple M2 Pro.
Las pruebas comparan cada documento con todos los demás, sin índice.

```sh
python3 -m pip install pyarrow==27.0.0
cargo build --release --locked --offline
python3 -B -m laboratorio.parecidos ./target/release/proximidad ../colecciones results/parecidos.md --descargar
```

## Límites

- El mismo artículo es una señal indirecta de parecido. No distingue un resultado malo de otro artículo sobre el mismo tema.
- TF-IDF solo ve palabras iguales. Dos textos que dicen lo mismo con otras palabras no se parecen.
- El índice ocupa cerca del doble que el de la fase 4a, porque guarda las listas en ambos sentidos.
