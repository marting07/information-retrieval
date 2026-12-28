# Fase 5 · kd-tree sobre documentos

¿Se puede evitar comparar con todos los documentos si cada uno es un punto en el espacio? Con 2 a 8 coordenadas sí. Pero
con tan pocas se pierden casi todos los vecinos verdaderos, y con 32 o más el árbol casi no ayuda.

[Motor](../../src/kdtree.rs) · [Pruebas](../../tests/kdtree.rs) · [Medición](../../laboratorio/vectores.py) · [Resultados](resultados.md)

## Ejemplo resuelto

**Podar.** La consulta es el punto (0,6, 0,8) y un nodo separa los puntos por la primera coordenada en 0,1. Se busca primero en
el lado derecho, donde está la consulta. Todo punto del lado izquierdo está al menos a 0,6 − 0,1 = 0,5. Si ya se encontró un
vecino a 0,3, ese lado completo se omite. Si el mejor está a 0,7, hay que visitarlo.

**Reducir.** Los [documentos de ejemplo](../../ejemplos/documentos.txt) tienen 31 términos en total. Aquí se resumen en dos coordenadas.

```sh
printf '1\n' | ./target/debug/proximidad vectores kdtree dispersion 2 3 ejemplos/documentos.txt
```

El documento 1 habla de espacios métricos. El más cercano resulta ser el 5, «El café de la mañana y el pan de la tarde», a 0,152, aunque no
comparten ningún término. Con todos los términos el más parecido es el 4, como muestra la [fase 4b](../fase4b/README.md#ejemplo-resuelto).

## Cómo funciona

1. Cada documento parte de su vector TF-IDF y se reduce a D coordenadas.
   - **Términos.** Conserva los D términos con mayor peso total en la colección.
   - **Dispersión.** Asigna cada término a una coordenada y a un signo mediante una función de dispersión. No descarta términos, pero los mezcla.
2. El vector reducido se divide entre su norma. Entre vectores unitarios d² = 2 − 2 cos, así que la distancia euclídea ordena igual que el coseno.
   Un documento que se queda sin términos no tiene vector ni vecinos.
3. El árbol parte por la mediana del eje con mayor amplitud, hasta tener hojas de 16 puntos o puntos iguales.

```text
buscar(nodo, cota)
    si es hoja, medir la distancia a sus puntos
    si no
        buscar en el lado de la consulta
        calcular la distancia mínima al otro lado, sumando lo que aporta cada eje
        si no supera al k-ésimo mejor, buscar en el otro lado
```

El árbol devuelve lo mismo que el barrido, también en los empates, que gana la línea menor.

## Resultados

MessIRve, 160 364 párrafos en español y 300 consultas de 10 vecinos. «Distancias» es la parte de los puntos que el árbol compara.
«Conservados» es la parte de los 10 más parecidos con el vector completo que sigue apareciendo.

| Coordenadas | Dispersión: distancias | Barrido ms | kd-tree ms | Conservados | Términos: distancias | Conservados |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 0,02 % | 0,569 | **0,001** | 0,0 % | 72,2 % | 0,0 % |
| 4 | 0,08 % | 0,570 | **0,003** | 0,0 % | 28,2 % | 0,0 % |
| 8 | 1,85 % | 0,573 | **0,022** | 0,0 % | 15,1 % | 0,0 % |
| 16 | 48,0 % | 0,589 | **0,456** | 0,1 % | 11,6 % | 0,2 % |
| 32 | 99,5 % | **0,737** | 1,177 | 0,6 % | 52,2 % | 0,7 % |
| 64 | 100 % | **1,073** | 2,102 | 1,8 % | 87,9 % | 1,2 % |

- **El árbol es muy bueno en pocas dimensiones.** Con 4 coordenadas mide 1 de cada 1 200 distancias y es más de 100 veces más rápido que el barrido.
- **Entre 8 y 32 deja de servir.** Con 16 ya compara la mitad de los puntos y ahorra una cuarta parte del tiempo. Con 32 los compara todos y tarda más que el barrido. Con más ejes las distancias se parecen entre sí y casi siempre cabe un vecino al otro lado. Es
  el mismo efecto que con [las palabras](../fase3b4/README.md), más marcado.
- **Pocas coordenadas no representan un documento.** Ni con 64 se conserva 2 % de los vecinos. Un párrafo se distingue por sus palabras raras, y
  hay 241 841 términos distintos.
- **Con términos, muchos vectores son iguales.** Con 2 coordenadas solo 36 % de los documentos tiene alguno de los dos términos, y muchos empatan.
  Por eso el árbol descarta menos que con 8 o 16.
- **Para documentos conviene el índice invertido.** Encuentra los vecinos exactos con todos los términos en 1,2 ms en esta misma medición.

El kd-tree sigue siendo una buena opción para datos que ya tienen pocas dimensiones, como coordenadas geográficas o colores.

## Cómo se midió

Usa SQuAD y MessIRve, descritas en la [fase 4a](../fase4a/README.md#cómo-se-midió), con semilla 1729. Los tiempos son la [mediana de tres rondas](../fase4a/README.md#cómo-se-midió)
en un Apple M2 Pro. Tarda unos dos minutos. El programa se detiene si el árbol y el barrido difieren en algún vecino o distancia.

```sh
python3 -m pip install pyarrow==27.0.0
cargo build --release --locked --offline
python3 -B -m laboratorio.vectores ./target/release/proximidad ../colecciones results/vectores.md --descargar
```

## Límites

- Solo se probaron dos reducciones sencillas. Otras que aprenden de los datos, como la descomposición en valores singulares, pueden conservar más vecinos.
- El resultado describe estos párrafos y no todos los datos de 16 dimensiones. Si los datos tienen una estructura más simple, el árbol puede podar más.
- Los tiempos solo sirven para comparar los métodos de esta tabla.
