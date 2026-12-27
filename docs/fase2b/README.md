# Fase 2b · Árbol de consultas fijas (FQT)

¿Cuántas veces hace falta calcular la distancia al mismo pivote? En este
[árbol de consultas fijas](../../src/fqt.rs), todos los nodos internos de
una profundidad usan el mismo pivote. Una consulta calcula esa distancia la
primera vez que llega a ese nivel y la conserva al cambiar de rama. Las
palabras, incluidos los pivotes, se recuperan en las hojas.

El [informe comparativo](informe.md) separa el trabajo que se ahorra en los
nodos internos del trabajo que todavía queda en las hojas. Compara el FQT
con el [BKT](../fase2a/README.md) y el [barrido](../fase1/README.md).

## Recorrido interactivo

Genera el [explorador](../../README.md#explorador-visual) con
`python3 -B -m laboratorio.visualizar --abrir`. Selecciona **Pivotes
compartidos**, **FQT** y **Hoja 1**. Busca **ab** con radio 1. Pulsa un nodo para ir a su primera
intervención o mueve el control de pasos para avanzar y retroceder.

1. Sigue las dos ramas que tienen **ab** como pivote. En el paso 2 calculamos
   la distancia cero. En el 5 la rama derecha la toma de la caché.
2. En el paso 6 la arista hacia **cc** vale 2. La distancia a **ab** vale 0,
   así que la cota inferior es |0 − 2| = 2. Supera el radio 1 y podemos
   descartar **cc** sin calcular su distancia a la consulta.
3. Al terminar, compara las tarjetas. Los tres métodos devuelven las mismas
   cuatro palabras. El FQT calculó cuatro distancias, el BKT y el barrido
   calcularon cinco. El visor cuenta tres reusos, uno entre nodos internos y
   dos en hojas. La columna de reusos del informe mide solo el primero.
4. Selecciona **k vecinos** con k = 1. Observa cuándo el radio pasa de infinito
   a cero y qué ramas dejan de ser útiles. Cambia la capacidad de hoja para
   ver cómo el árbol distribuye el trabajo entre pivotes y hojas.

El contorno marca el paso actual. El violeta representa una lectura de la
caché y el naranja identifica ramas descartadas. Los vecinos del panel
cambian en cada paso. Las tarjetas inferiores siempre muestran el costo
final de la consulta, medido en evaluaciones de Levenshtein.

## Ejemplo resuelto

Construimos el árbol con el [diccionario de cinco palabras](../../ejemplos/fqt.txt)
y capacidad de una cadena distinta por hoja. Cada arista lleva la distancia
al pivote de su nivel.

```text
Nivel 0 · pivote aa
├─ 0 → [aa]
├─ 1 → Nivel 1 · pivote ab
│      ├─ 0 → [ab]
│      └─ 1 → [ac]
└─ 2 → Nivel 1 · pivote ab
       ├─ 1 → [bb]
       └─ 2 → [cc]
```

El pivote **ab** también divide la rama de **bb** y **cc**, aunque pertenece a
otra rama. La hoja **aa** termina antes. La construcción calcula cinco
distancias al primer pivote y cuatro al segundo, nueve en total.

### Consulta ab con radio 1

| Paso | Operación | Cálculos nuevos |
| --- | --- | ---: |
| Raíz | d(ab, aa) = 1. Las tres ramas siguen abiertas. | 1 |
| Rama 1 | d(ab, ab) = 0. Se admiten las aristas 0 y 1. | 1 |
| Rama 2 | Se reutiliza el 0 del nivel 1 y se descarta la arista 2 hacia cc. | 0 |
| Hojas | Se recuperan las distancias de aa y ab de la caché y se evalúan ac y bb. | 2 |

El resultado ordenado es **ab, aa, ac, bb**, con distancias 0, 1, 1 y 1.
La tabla agrupa el trabajo por nivel. El código recorre el árbol en profundidad.
Hay cuatro evaluaciones frente a cinco del barrido. Hubo una reutilización
entre nodos y dos en hojas. Sería incorrecto restar las tres de las cinco
comparaciones del barrido, que nunca calculó distancias de navegación.

```sh
cargo build --release --locked --offline
printf 'ab\n' | ./target/release/proximidad --fqt 1 radio 1 ejemplos/fqt.txt
printf 'ab\n' | python3 -B -m laboratorio.buscar --fqt 1 ./target/release/proximidad ejemplos/fqt.txt knn 2
```

Con dos vecinos se obtienen **ab** y **aa**. Entre los tres registros a una
edición gana el de menor número de línea. Quitar la opción y su capacidad
activa el barrido. Sustituir ambas por `--bkt` selecciona el árbol BK.

## Construcción y terminación

La capacidad B es positiva y cuenta cadenas distintas. Agrupamos las
repeticiones con una tabla temporal de la biblioteca estándar y mantenemos
sus identificadores originales. El orden de construcción sigue las primeras
apariciones de las palabras. Nunca depende del orden de iteración de la tabla.

```text
crear la raíz con todos los grupos si el diccionario tiene datos
mientras haya hojas pendientes con más de B grupos
    elegir el primer grupo de la primera hoja más grande como pivote del nivel
    para cada hoja pendiente
        separar los grupos según su distancia exacta al pivote común
        crear un hijo por cada distancia observada
        pasar al siguiente nivel solo los hijos que excedan B grupos
```

La elección del pivote es una decisión de esta implementación. Al menos un
grupo se aísla por el borde cero en cada nivel, por identidad de la métrica.
Así, incluso si alguna otra rama produce un solo hijo, el proceso termina.
La capacidad determina cuándo se detiene cada rama. En la fase 2c se estudiará
qué cambia al fijar de antemano la altura.

## Poda y consulta exacta

Para un pivote p del nivel j, la caché guarda D = d(q,p). Todo elemento x
de una rama con etiqueta e cumple d(p,x) = e. Por la desigualdad triangular,
d(q,x) ≥ |D − e|. La mayor cota a lo largo de la ruta también es válida.
Cada nivel se alcanza a través del anterior, por lo que basta un vector de
distancias que crece con la ruta más profunda visitada.

```text
crear una caché vacía y apilar la raíz existente con cota 0
mientras queden nodos
    extraer un nodo y su cota
    si la cota supera el radio actual, descartar el subárbol
    si es un nodo interno del nivel j
        si falta D[j], calcular la distancia al pivote j
        para cada arista e
            actualizar la cota con máximo(cota, |D[j] − e|)
            conservar el hijo si la cota no supera el radio actual
        en k-NN, seguir con el pendiente de menor cota de todo el árbol
    si es una hoja
        para cada grupo, recuperar la distancia si fue pivote o calcularla
        ofrecer todos sus identificadores admisibles al montículo
devolver resultados ordenados por distancia y línea
```

Para k vecinos, el radio comienza ilimitado. Al retener k registros, pasa a
ser la distancia del peor candidato. Se vuelve a comprobar al extraer cada
nodo porque pudo disminuir. Se conserva la igualdad para resolver empates.
Los pivotes son candidatos solo en su hoja. Su evaluación ya existe en la
caché porque el camino hacia esa hoja pasó por el nivel que los eligió.

## Costo y contadores

Sean N las líneas, U las cadenas distintas, H los niveles con pivote y M los
nodos totales. Sea L la longitud máxima en escalares Unicode, incluida la
consulta. Una distancia cuesta O((L+1)²). En la construcción se evalúan a lo
sumo U × H distancias. El reparto busca la etiqueta entre un máximo de L+1
valores por nodo. Con la agrupación inicial de costo esperado lineal en el
texto, el tiempo esperado es O(N(L+1) + UH(L+1)²). Los vectores persistentes
del índice ocupan O(N+M) espacio, más una copia de las cadenas distintas guardada
en el orden de las hojas. Las ramas de un solo hijo también consumen
memoria.

Si se alcanzan P niveles y se hacen F cálculos nuevos en hojas, hay exactamente
P + F evaluaciones, con P ≤ H. Un pivote nunca se recalcula en su hoja,
de modo que P + F ≤ U. El contador de reutilizaciones internas es el número
de nodos internos visitados menos P. Visitar muchas ramas puede ser costoso
aunque casi todas sus distancias a pivotes ya estén disponibles.

Con A aristas examinadas, C registros ofrecidos y h resultados retenidos, el
tiempo de consulta es O((P+F)(L+1)² + A + C log(h+2) + L + 1). El espacio de
trabajo es O(M+H+L+h) en el peor caso. No se garantiza búsqueda sublineal.

## Experimento y resultados

[Tabla de tiempos, conteos y gráfica](informe.md) · [Generador](../../laboratorio/experimento_fqt.py)

```sh
python3 -B -m laboratorio.experimento_fqt ./target/release/proximidad results/fase2b
```

- Revisión `2d23af1`, Apple M2 Pro, 16 GiB, macOS 26.5.2, Rust 1.100.1 en
  release y Python 3.11.4. Los datos son sintéticos.
- El generador compartido con la fase 2a toma prefijos de 256, 1024, 4096
  y 16 384 palabras de ocho letras, semilla 1729. Cambia la última letra
  de las primeras 24 por un cero. En radio 0 se esperan respuestas vacías.
- En el diccionario mayor se añade un control con 24 palabras elegidas del
  resto, semilla 1730. Se fijan de antemano las capacidades 1, 4 y 16 sin
  ajustarlas al control. Se comparan radios 0, 1, 2 y los cinco vecinos.
- El orden de los cinco métodos rota por serie. Cada proceso prepara un
  índice para todo el lote. Se descarta el calentamiento de 24 consultas
  y se miden cinco repeticiones. El p95 es el valor 114 de 120 ordenados.
  Rust mide la búsqueda sin carga, construcción, CSV ni Python.
- La memoria del índice estima la capacidad de sus vectores persistentes.
  El máximo de memoria residente entre procesos hijos se mide mediante
  `getrusage`. Se comparan palabras, distancias, identificadores y orden.

Estas mediciones son anteriores a la copia contigua de las palabras y a la distancia con límite.
Los conteos no cambian, pero los tiempos y la memoria sí. A escala se miden en la
[fase 3b.3](../fase3b3/fqt.md).

### Qué aporta la caché

En el control de radio 1, el FQT de capacidad 1 calculó en promedio **26,7**
distancias a pivotes y reutilizó esas distancias **10 962,2** veces entre nodos.
Todavía necesitó 6 749,8 evaluaciones nuevas en hojas. El total medio fue
6 776,5 frente a 4 697,3 del BKT y 16 384 del barrido.

La capacidad 16 redujo los nodos de 38 629 a 3 984 y el espacio del índice
de 3 547,8 a 1 122,5 KiB. Aunque examinó más palabras en hojas, su mediana
fue menor que con capacidad 1 (0,8609 frente a 1,0045 ms). El BKT fue más
rápido en esta consulta (0,4957 ms). En el control de cinco vecinos, todas
las variantes del FQT calcularon 16 384 distancias y el barrido fue más rápido.

Una exportación limpia reprodujo los conteos de las 20 series y las 16 filas de
construcción. Las medianas del control de radio 1 fueron 1,0170 ms para barrido,
0,5079 para BKT y 0,9890, 0,8891 y 0,8515 para FQT de capacidad 1, 4 y 16.
Las diferencias dependen del corpus, el orden y el equipo. Los dos ensayos
no establecen una capacidad óptima universal.

## Validación y lecturas

Las [pruebas en Rust](../../tests/fqt.rs) cubren 15 órdenes, 18 consultas,
21 configuraciones y cinco capacidades. También verifican datos equidistantes,
diccionarios vacíos, duplicados, Unicode, límites, cambio de radio y reutilización.
Las [pruebas de integración](../../tests/test_integration.py) comprueban lotes
y la [interfaz de medición](../arquitectura.md).

- Baeza-Yates, Cunto, Manber y Wu (1994), [Proximity Matching Using Fixed-Queries Trees](https://dsl.cds.iisc.ac.in/~course/TIDS/papers/fq.pdf#page=1).
- Chávez, Navarro, Baeza-Yates y Marroquín (2001), [Searching in Metric Spaces, sección 5.1.1](https://dsl.cds.iisc.ac.in/~course/TIDS/papers/metric.pdf#page=11).
- Hjaltason y Samet (2003), [Index-Driven Similarity Search in Metric Spaces](https://www.cs.umd.edu/users/hjs/pubs/hjaltasontods03.pdf#page=31).
