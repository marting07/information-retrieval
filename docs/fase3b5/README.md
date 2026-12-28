# Fase 3b.5 · Explorar los resultados medidos

El explorador incluye las mediciones de los índices de palabras y de documentos junto a los recorridos paso a paso.
No repite ninguna: lee las tablas publicadas en `docs`.

```sh
python3 -B -m laboratorio.visualizar --abrir
```

Pulsa **Ver resultados medidos**. El archivo también queda en `results/visor-resultados.html` y se abre sin conexión.

![Mediana de cada método con radio 3 y un millón de palabras en español](resultados.png)

## Qué índices incluye

| Medición | Métodos | Se compara con |
| --- | --- | --- |
| Cuatro mediciones con vocabularios reales | BKT, FQT, FQA y permutantes | Barrido, con filtro por longitud y sin él |
| [Altura fija](../fase2c/README.md) | FHFQT y FQT, con palabras sintéticas | Barrido |
| [Buscar por términos](../fase4a/README.md) | Índice invertido con TF-IDF y BM25 | Entre sí, por la calidad del orden |
| [Documentos parecidos](../fase7/README.md) | Grafos k-NN, HSP y [NSW](../fase7/nsw.md) | Índice invertido, que da la respuesta exacta |
| [Documentos parecidos con pocas coordenadas](../fase5/README.md) | kd-tree | Barrido de los mismos vectores e índice invertido |
| [Copias](../fase6/README.md) | MinHash y LSH | Índice de secuencias, que da la respuesta exacta |

![Recall de los grafos con 2 000 visitas sobre 160 064 párrafos](documentos.png)

## Qué se puede elegir

| Filtro | Para qué sirve |
| --- | --- |
| Medición | Elegir un experimento con sus propias condiciones. |
| Idioma, palabras y consulta | Fijar el caso que se compara. En documentos son la colección, su tamaño y el ajuste que varía, como las visitas o las coordenadas. |
| Medida | Ver tiempo, calidad, distancias calculadas, construcción o memoria, según lo que se publicó. |
| Índices | Ocultar o mostrar familias de métodos. |

## Cómo leerlo

- **Costo.** El punto da el valor y la lista empieza por el mejor. Los tiempos usan un eje logarítmico. Las demás
  medidas empiezan en cero.
- **Calidad.** Los métodos aproximados aparecen con un círculo vacío y su recall. Un tiempo menor con recall menor de 100 % no
  equivale a la misma respuesta.
- **Una misma pérdida no significa lo mismo.** En los grafos el recall cuenta los diez vecinos exactos encontrados. En el kd-tree se pierden
  vecinos al reducir los documentos, no al buscar. En copias se cuentan parejas de toda la colección.
- **Variabilidad.** La línea va de la mediana al percentil 95, cuando se publicó. No es un intervalo de confianza. Mide
  cuánto cambian las consultas, no la incertidumbre de la medición.
- **Procedencia.** El panel lateral indica el equipo, la muestra, el código medido y la tabla original.

## Por qué no se mezclan las mediciones

Se hicieron con equipos y versiones distintas del motor. El mismo barrido filtrado con radio 3 y un millón de palabras en
español tarda 44,1 ms en la matriz y 31,7 en la medición del FQT, porque el motor cambió entre ambas. Comparar un método de una con
otro de la otra atribuiría al índice una mejora ajena. Por eso el explorador muestra una medición a la vez.

Buscar palabras y buscar documentos son además tareas distintas. Los tiempos de un FQT y de un grafo HSP no dicen cuál es mejor.

## Al publicar otra medición

La lista de mediciones y sus condiciones está en [`resultados.py`](../../laboratorio/resultados.py). El lector falla si una tabla tiene
una columna que no conoce, para no omitirla en silencio.
