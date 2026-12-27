# Fase 7b · Grafo NSW

¿Hace falta conocer los vecinos exactos para construir un buen grafo? [HSP y k-NN](README.md) los calculan todos primero. **NSW**, grafo navegable de mundo
pequeño, inserta los documentos uno por uno y busca los vecinos de cada uno en el propio grafo que va creciendo.

Con 160 064 párrafos se construye en 37 segundos con un hilo, unas 7 veces menos cómputo que HSP. Pero encuentra menos: 75 % frente a 93 %, con 2 000 visitas por consulta.

[Motor](../../src/graph.rs) · [Pruebas](../../tests/graph.rs) · [Medición](../../laboratorio/nsw.py) · [Resultados](resultados-nsw.md)

## Cómo funciona

```text
para cada documento, en el orden dado
    buscarlo en el grafo de los ya insertados, con un máximo de visitas
    enlazarlo en ambos sentidos con los mejores que encontró
```

- **Los primeros enlaces sirven de atajos.** Cuando hay pocos documentos, los «más parecidos» pueden ser muy distintos. Esos enlaces se
  conservan y permiten cruzar la colección.
- **Los errores se acumulan.** Si una inserción no encuentra a sus vecinos, las siguientes buscan en un grafo peor.

```sh
printf 'espacios métricos\n' | ./target/debug/proximidad nsw 2 4 orden 3 4,5 ejemplos/documentos.txt
```

Los números son los enlaces y las visitas por inserción, los resultados por consulta y las visitas por consulta. Con `azar` los documentos se
insertan mezclados, siempre igual.

## Resultados

MessIRve, 160 064 párrafos y las mismas 300 consultas que en k-NN y HSP. Las tres últimas columnas dan el recall de los 10 más parecidos según las visitas por consulta.

| Grafo | Enlaces por documento | Construcción | 1 000 | 2 000 | 4 000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| HSP | 23,4 | 68 s con 4 hilos | **81,1 %** | **92,7 %** | **96,6 %** |
| 16-NN | 24,1 | 67 s con 4 hilos | 75,6 % | 87,6 % | 95,0 % |
| NSW, 12 enlaces y 500 visitas | 24,0 | 18 s con 1 hilo | 44,0 % | 55,6 % | 66,6 % |
| NSW, 12 enlaces y 1 000 visitas | 24,0 | 37 s con 1 hilo | 61,4 % | 75,4 % | 82,5 % |
| NSW, 12 enlaces y 2 000 visitas | 24,0 | 81 s con 1 hilo | 66,5 % | 82,9 % | 90,0 % |

- **Las visitas al insertar son lo que más importa.** Duplicarlas de 1 000 a 2 000 duplica el tiempo y sube el recall de 75 a 83 % con 2 000 visitas por consulta.
- **Más enlaces no ayudan.** Con 6 enlaces se obtiene casi lo mismo que con 12, y con 24 baja, porque cada paso gasta más visitas.
- **El orden importa poco aquí.** Mezclar los documentos cambia el recall entre 0,5 y 3,5 puntos.
- **En una colección chica casi empata.** En SQuAD, con 20 658 párrafos, 12 enlaces y 1 000 visitas llegan a 97,2 % con 2 000 visitas, frente a 99,3 % de HSP.
- **Para estos documentos conviene HSP.** Aquí los vecinos exactos salen del índice invertido y se calculan en paralelo. NSW tendría ventaja con datos sin
  un índice así, donde obtener los vecinos exactos exige comparar todas las parejas, o cuando llegan documentos nuevos todo el tiempo.

## Cómo se midió

Igual que [k-NN y HSP](README.md#cómo-se-midió). Todas las formas tardan unos cinco minutos.

```sh
python3 -B -m laboratorio.nsw ./target/release/proximidad ../colecciones results/nsw.md --descargar
```

## Límites

- **Conviene comparar por visitas, no por milisegundos.** En el servidor compartido la misma búsqueda en HSP con 2 000 visitas tomó 0,61 ms en una corrida y 0,89 en otra. En
  una misma corrida, cada visita cuesta casi lo mismo en todos los grafos.
- La búsqueda usa una sola cola con presupuesto y entradas repartidas. El artículo repite búsquedas desde entradas al azar y se detiene cuando ya no mejora.
- La construcción usa un hilo, porque cada inserción depende de las anteriores.
- HNSW, la versión posterior con varias capas, no está incluida.

## Lectura

Malkov, Ponomarenko, Logvinov y Krylov, [Approximate nearest neighbor algorithm based on navigable small world graphs](https://doi.org/10.1016/j.is.2013.10.006), 2014.
