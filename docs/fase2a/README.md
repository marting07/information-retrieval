# Fase 2a · Árbol de Burkhard y Keller

¿Cuándo compensa construir un árbol para buscar palabras? El [árbol BK](../../src/bkt.rs)
usa la distancia de Levenshtein para excluir subárboles completos. La
[referencia exhaustiva](../fase1/README.md) permite comprobar cada respuesta.
El [informe experimental](informe.md) compara tanto el costo de construcción
como la latencia y el trabajo evitado.

## Ejemplo resuelto

Insertamos las cuatro palabras del [diccionario](../../ejemplos/palabras.txt)
en orden de línea. Cada arista lleva la distancia al pivote que la origina.

```text
casa (1)
├── 1 ── casas (2)
│        └── 2 ── cosa (3)
└── 5 ── perro (4)
```

**Construcción.** La raíz es casa. Tanto casas como cosa distan 1 de la raíz.
La primera ocupa la arista 1 y la segunda desciende por ella. Desde casas,
sustituir la primera a por o y borrar la última s cuesta 2. Perro dista 5 de
casa. Se hicieron cuatro evaluaciones de distancia para construir cuatro nodos.

**Consulta casa, radio 1.** La raíz coincide. Se visita la rama 1 y se excluye
la rama 5. En casas, la distancia a la consulta es 1 y la arista hacia cosa
vale 2. La cota para cosa es |1 − 2| = 1. Se visita porque el radio incluye
el límite. El resultado es casa, casas y cosa, en ese orden, con tres
evaluaciones en lugar de cuatro.

**Consulta perro, radio 0.** En la raíz, la distancia a la consulta es 5.
La rama 1 queda a una distancia mínima de 4. Una sola rama descartada evita
dos nodos, casas y cosa. Solo se comparan casa y perro.

## Por qué la poda es exacta

Cada nodo representa una cadena distinta. Al insertar x en un pivote p, la
única salida posible es la arista e = d(p,x). Por inducción, **todo** registro
bajo esa arista tiene la misma distancia e al pivote p, aunque esté a varios
niveles de profundidad. Las copias idénticas comparten nodo y conservan todos
sus números de línea.

Si D = d(q,p), la desigualdad triangular en ambos sentidos da

$$
d(q,x) \geq |D-e|.
$$

Solo se puede descartar la rama si esa cota supera el radio r. Esto equivale
a conservar las aristas entre D − r y D + r, incluidos los extremos. El código
usa la diferencia absoluta sin signo para evitar desbordamientos y conserva
la mayor cota de los antepasados.

### k vecinos y empates

Al principio el radio es ilimitado. Al reunir k registros, el peor candidato
del montículo máximo fija el radio. Cada sustitución puede reducirlo o dejarlo
igual. Una rama pendiente debe comprobarse de nuevo antes de visitarla.

Se visita siempre la rama pendiente de menor cota de **todo** el árbol, como en el
retroceso con prioridad de [Chávez y otros](https://users.dcc.uchile.cl/~gnavarro/ps/acmcs01.2.pdf),
sección 5.2.3. Ningún nodo con cota mayor que la distancia del último vecino
llega a evaluarse. Las cotas son enteras, así que basta una pila por cada valor.
Con radio fijo el orden no cambia las visitas y se conserva una sola pila.
Antes solo se elegía la mejor rama entre los hijos de cada nodo. El FQT y el
FHFQT usan la misma regla. Porcentaje de distancias calculadas con 100 000 formas de
la [fase 3b](../fase3b1/README.md), semilla 1729 y 60 consultas por idioma, antes → ahora.

| k | BKT, español | BKT, inglés | FQT 16, español | FQT 16, inglés |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 3,40 → 1,88 | 5,84 → 2,05 | 5,35 → 3,41 | 8,69 → 3,91 |
| 5 | 28,22 → 21,72 | 30,88 → 26,87 | 35,54 → 28,26 | 44,95 → 40,18 |
| 10 | 38,12 → 32,92 | 40,55 → 35,71 | 47,15 → 41,68 | 57,01 → 51,58 |
| 20 | 45,14 → 38,81 | 47,57 → 42,24 | 54,46 → 48,04 | 64,98 → 59,58 |

Menos distancias no siempre es menos tiempo. Saltar entre ramas lejanas aprovecha
peor la memoria contigua. En un servidor ruidoso la latencia del BKT subió en
algunos casos y bajó en otros. Los informes de las fases 2 y 3b se midieron con
el orden anterior.

Ejemplo para k = 1, consulta **abb** y líneas **aaa**, **aab**, **abc**.
El nodo abc se visita antes que aab y queda a distancia 1. El subárbol de aab
tiene cota 1. Podarlo por igualdad perdería aab, que también dista 1 y gana por
línea anterior. Por eso el descarte usa estrictamente `cota > radio`.

## Pseudocódigo

```text
insertar(registro)
    si no hay raíz, crearla y terminar
    p ← raíz
    repetir
        e ← distancia(registro, p)
        si e = 0, guardar la línea en p y terminar
        si no hay hijo por e, crearlo con el registro y terminar
        p ← hijo por e

consultar(q, modo)
    guardar (raíz, 0) como pendiente si hay raíz
    mientras queden nodos pendientes
        extraer (p, cota), en k-NN el de menor cota de todos los pendientes
        si cota > radio actual, contar la rama descartada y continuar
        t ← radio actual + mayor arista de p, o solo el radio si p es hoja
        D ← distancia(q, p) con límite t
        si D supera t, contar todas sus ramas como descartadas y continuar
        si D ≤ radio actual, ofrecer al montículo cada línea de p con distancia D
        para cada arista e hacia un hijo
            nueva ← máximo(cota, |D − e|)
            si nueva > radio actual, contar la rama descartada
            en otro caso, guardar (hijo, nueva) como pendiente
    devolver el montículo ordenado por distancia y línea
```

El [límite](../fase1/README.md#distancia-con-límite) no cambia qué se visita. Si D supera
el radio más la mayor arista, |D − e| supera el radio para todas las aristas. Las trazas
del visor calculan siempre la distancia completa.

## Complejidad y límites

Con N registros, U cadenas distintas y altura H, el árbol guarda U nodos,
U − 1 aristas si está poblado y N − U identificadores adicionales. La memoria
del índice es O(N). El diccionario conserva el texto una sola vez por registro.
El recorrido y la inserción son iterativos.

Para longitudes máximas L, una distancia cuesta O((L+1)²). La construcción
realiza como máximo O(N(H+1)) distancias. Buscar una arista en el vector de
hijos cuesta hasta el grado del nodo. Con Levenshtein, hay a lo sumo L
etiquetas positivas diferentes por nodo. El orden de inserción puede producir
una cadena de altura U − 1 y un costo cuadrático en el número de registros.

Una consulta evalúa V ≤ U pivotes y examina las aristas de esos nodos, a lo
sumo U − 1 para un árbol no vacío. Sean A las aristas examinadas, C los
registros ofrecidos y h los resultados retenidos. El tiempo está acotado por
O(V(L+1)² + A + (C+h) log(h+2)), tomando L también sobre la consulta y
sumando su lectura. La pila, la fila de distancias y el montículo usan
O(U + L + h) espacio auxiliar en el peor caso. No hay garantía de tiempo
logarítmico. Con radio amplio pueden visitarse todos los nodos.

## Cómo reproducirlo

Desde la raíz, con el [entorno del laboratorio](../../README.md):

```sh
cargo build --release --locked --offline
printf 'casa\nperro\n' | ./target/release/proximidad --bkt radio 1 ejemplos/palabras.txt
printf 'casa\n' | python3 -B -m laboratorio.buscar --bkt ./target/release/proximidad ejemplos/palabras.txt knn 2
python3 -B -m laboratorio.experimento_bkt ./target/release/proximidad results/fase2a
```

Quitar `--bkt` permite repetir la búsqueda exhaustiva. El índice se crea una vez
por proceso y se reutiliza en todo el lote. Los [campos CSV](../arquitectura.md)
permiten separar la construcción de cada consulta.

### Diseño experimental

- Revisión del [motor](../../src/bkt.rs) y del [generador](../../laboratorio/experimento_bkt.py) `c65f3a3`.
  Apple M2 Pro, 16 GiB, macOS 26.5.2, Rust 1.100.1 en release y Python 3.11.4.
- Se reproduce el corpus sintético de la fase 1 con semilla 1729. Cada palabra
  tiene ocho letras. La consulta sustituye la última letra por 0, ausente
  del alfabeto. Por tanto, el radio 0 mide búsquedas sin coincidencias.
- Se usan los primeros 24 registros para comparar con la fase 1. Como estos
  ocupan posiciones tempranas del árbol, se añade un control con otras 24
  palabras elegidas sin reemplazo entre las restantes del mayor diccionario
  (semilla 1730). No hubo ajuste de parámetros.
- Cuatro tamaños y cuatro modos, más cuatro series de control, dan 20 series.
  Cada método calienta con un lote y repite cinco veces las 24 consultas.
  Se alterna el orden de los métodos entre modos. Se comparan identificadores,
  cadenas, distancias y orden antes de calcular estadísticas.
- El p95 es la observación 114 de 120 ordenadas. Los tiempos de consulta en
  Rust excluyen carga, construcción, transporte y Python. La memoria residente
  máxima se obtiene mediante `getrusage` sobre procesos hijos. La capacidad
  reservada del índice se calcula por separado.
- La poda es 100 × (1 − V/U) para U positivo. Agrupar duplicados ahorra N − U
  comparaciones adicionales. Una rama podada puede representar muchos nodos.

### Resultados e interpretación

[Tabla completa y gráfica](informe.md)

En 16 384 palabras con radio 1, la mediana pasó de 1,0235 a 0,4235 ms.
Construir el BKT costó 13,2699 ms. Dividir ese costo por el ahorro de 0,6000 ms
sugiere unas 23 consultas similares para amortizar la construcción. Es una
estimación con medianas, sin contar transporte ni carga. Con otra muestra de
consultas la poda bajó del 75,61 % al 71,33 %.

Con radio 2 se evitaron el 30,50 % de los nodos, pero el tiempo subió de
1,0203 a 1,1540 ms. En 5-NN el control solo evitó el 0,01 % de los nodos.
Visitar el árbol y gestionar las ramas también cuesta tiempo. Este resultado
depende del alfabeto, las longitudes, las consultas y el orden de inserción.
No se extrapola a lenguas naturales ni a otros corpus.

Una segunda ejecución desde una exportación limpia regeneró la gráfica y
repitió los conteos de las 20 series. Para radio 1 y 16 384 palabras,
las medianas fueron 1,0370 y 0,4355 ms. Las dos ejecuciones dieron coincidencia
exacta en las 2 400 comparaciones medidas de cada una.

## Pruebas y referencias

Las [pruebas del BKT](../../tests/bkt.rs) comparan 15 rotaciones del corpus,
18 consultas y 21 configuraciones por rotación. Cubren también radios extremos,
empates, poda al volver a la pila y mil copias de una palabra. Las
[pruebas de integración](../../tests/test_integration.py) verifican el contrato
del lote, duplicados, comillas, resultados vacíos y Unicode.

- Burkhard y Keller (1973), [Some Approaches to Best-Match File Searching](https://doi.org/10.1145/362003.362025).
- Chávez, Navarro, Baeza-Yates y Marroquín (2001), [Searching in Metric Spaces, sección 5.1.1](https://dsl.cds.iisc.ac.in/~course/TIDS/papers/metric.pdf#page=11).
