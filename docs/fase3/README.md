# Fase 3 · Permutantes y búsqueda aproximada

¿Cuántos vecinos se conservan al verificar solo una parte del diccionario?
Un **permutante** es una palabra de referencia. Cada objeto ordena las
mismas P referencias de la más cercana a la más lejana. Para una consulta
se calcula ese orden y se buscan las B líneas con el orden más parecido.
Solo esas líneas compiten por un lugar en el resultado.

[Motor](../../src/permutants.rs) · [Pruebas](../../tests/permutants.rs) · [Informe](informe.md)

## Recorrido interactivo

Ejecuta `python3 -B -m laboratorio.visualizar --abrir` desde la raíz. Pulsa
**Restablecer ejemplo** para volver a **Vocabulario**, consulta **palo**,
tres vecinos, tres referencias y tres candidatos.

![Permutaciones para palo al terminar la verificación del tercer candidato](visor.png)

1. En los pasos 1 a 3 se mide la distancia de **palo** a **gato** (2),
   **gata** (3) y **pato** (1). La franja azul muestra el orden de la
   consulta, **pato → gato → gata**.
2. En el paso 4 se comparan las siete filas. Las celdas naranjas marcan
   referencias que cambian de posición. La columna **ΣΔ²** suma los
   cuadrados de los desplazamientos. Menor suma implica mayor prioridad.
3. Los pasos 5 a 7 verifican **pato**, **perro** y **palo**. Pulsa una fila
   elegida para ir a su verificación. Las tres tienen el mismo orden que
   la consulta, pero sus distancias reales son 1, 3 y 0.
4. Sube **Candidatos** a 4 y luego a 5. Con cuatro entra **rato**. Con
   cinco entra **gato**, que gana el empate a distancia 2 por aparecer
   antes en el diccionario. El recall@3 pasa de 2/3 a 3/3.
5. Prueba **Por radio** con radio 0 y dos candidatos. La [lista de
   palabras](../../ejemplos/animales.txt) contiene **palo**, pero queda
   en el tercer lugar del orden aproximado. Sube a tres para recuperarla.

| Línea | Palabra | Referencias ordenadas | ΣΔ² | Levenshtein a palo |
| ---: | --- | --- | ---: | ---: |
| 3 | pato | pato, gato, gata | 0 | 1 |
| 5 | perro | pato, gato, gata | 0 | 3 |
| 7 | palo | pato, gato, gata | 0 | 0 |
| 4 | rato | gato, pato, gata | 2 | 2 |
| 1 | gato | gato, gata, pato | 6 | 2 |
| 2 | gata | gata, gato, pato | 8 | 3 |
| 6 | gota | gata, gato, pato | 8 | 4 |

La última columna permite comprobar el ejercicio completo. El motor consulta
solo las distancias necesarias. Con B = 3 calcula cinco distancias, tres
a referencias y dos nuevas. La de **pato** se reutiliza. La distancia a
**gato** se conoce desde el principio, pero el presupuesto se aplica incluso
a las referencias. Esta decisión permite estudiar la selección por orden sin
añadir candidatos por otra vía.

## Representación y búsqueda

Sea rₓ(j) la posición de la referencia j al ordenar sus distancias a x.
Guardamos las posiciones desde cero en el orden original de las referencias.
Es la **permutación inversa**. La diferencia entre órdenes es la Rho de
Spearman sin raíz, S(q,x) = Σⱼ (r_q(j) − rₓ(j))². Quitar la raíz no cambia el orden.

Para **palo** las posiciones de **gato, gata, pato** son (1, 2, 0).
Para **gato** son (0, 1, 2). La suma es 1² + 1² + 2² = 6. Una suma cero
puede corresponder a palabras diferentes. No permite descartar una rama
con la garantía de los [árboles métricos](../fase2c/README.md).

```text
seleccionar las primeras P cadenas distintas por orden de línea
para cada línea del diccionario
    medir Levenshtein a las P referencias y guardar sus posiciones

para cada consulta
    medir Levenshtein a las P referencias y conservar las distancias
    calcular sus posiciones con el mismo desempate
    recorrer todas las filas y calcular S
    contar los puntajes en un histograma y localizar el corte de las B mejores
    tomar todas las líneas bajo el corte y, dentro de él, las menores por (S, línea)
    recorrer las líneas elegidas
        reutilizar la distancia si la línea es referencia o calcularla
        aplicar el radio o actualizar el montículo de k vecinos
    devolver las líneas por (Levenshtein, línea)
```

Levenshtein opera sobre escalares Unicode, sin normalización y con costos
unitarios. Los empates de referencias, puntajes y vecinos se resuelven por
línea original. Cada duplicado conserva su propia fila. La búsqueda por
radio puede omitir vecinos, aunque cada resultado satisface el radio.
Con B menor que k se pueden obtener menos de k vecinos. Con B ≥ N se
recupera la lista exacta. El [contrato](../arquitectura.md#índice-opcional-de-la-fase-3)
detalla los parámetros y contadores.

### Por qué Rho y no Footrule

[Chávez, Figueroa y Navarro](https://users.dcc.uchile.cl/~gnavarro/ps/tpami07.pdf),
sección III.B, obtienen peor orden con Footrule, que suma |r_q(j) − rₓ(j)|.
Las primeras mediciones de esta fase usaban Footrule. Comparamos ambas con 100 000
formas de la [fase 3b](../fase3b1/README.md), semilla 1729 y 40 consultas por idioma.
Este es el recall medio, Footrule → Rho.

| Consulta | P | B | Español | Inglés |
| --- | ---: | ---: | ---: | ---: |
| 5 vecinos | 16 | 1 000 | 0,620 → 0,615 | 0,575 → 0,590 |
| 5 vecinos | 16 | 5 000 | 0,765 → 0,800 | 0,790 → 0,790 |
| 5 vecinos | 32 | 1 000 | 0,770 → 0,820 | 0,720 → 0,745 |
| 5 vecinos | 32 | 5 000 | 0,935 → 0,940 | 0,895 → 0,890 |
| Radio 1 | 16 | 1 000 | 0,690 → 0,698 | 0,690 → 0,732 |
| Radio 1 | 16 | 5 000 | 0,785 → 0,828 | 0,871 → 0,853 |
| Radio 1 | 32 | 1 000 | 0,840 → 0,905 | 0,829 → 0,887 |
| Radio 1 | 32 | 5 000 | 0,935 → 0,948 | 0,940 → 0,940 |

Con palabras reales Rho mejora 11 de 16 casos, empata 2 y empeora 3. En cambio, con
las palabras sintéticas de abajo mejora 10 de 72 combinaciones y empeora 28. Las
diferencias son pequeñas y las muestras también. Se elige Rho porque el
objetivo son vocabularios reales.

## Costo y calidad

Sean N las líneas, P las referencias, C = min(B,N), R los candidatos que
también son referencias y L la máxima longitud incluida la consulta.
La tabla contiene N × P posiciones de un byte, con P hasta 256. Su construcción calcula N × P distancias
y cuesta O(NP((L+1)² + log(P+1))) en tiempo esperado, incluida la selección
inicial por tabla de dispersión. El índice ocupa O(NP + N + P).

Cada consulta calcula P + C − R distancias reales. Aun con un presupuesto
pequeño recorre las N filas. El tiempo es O((P+C−R)(L+1)² + P log(P+1)
+ NP + N + E log(C+1)), con E las líneas que caen en la cubeta del corte. El espacio auxiliar es O(P+N+L) sin trazas. Para
ejemplos pequeños el visor conserva también los estados intermedios.

El recall@k divide el número de identificadores correctos entre el tamaño
de la respuesta exacta de k vecinos. Para radio se utiliza el conjunto exacto
de ese radio. Si está vacío, el visor indica que el recall queda sin
referencia. El informe excluye esos casos de la media y los cuenta aparte.

## Experimento reproducible

[Gráfica y tablas](informe.md) · [Generador](../../laboratorio/experimento_permutantes.py)

```sh
cargo build --release --locked --offline
python3 -B -m laboratorio.experimento_permutantes ./target/release/proximidad results/fase3
```

- Los datos del informe corresponden a la revisión `ea1c3af`, que usaba Footrule, Apple M2 Pro, 16 GiB, macOS 26.5.2, Rust 1.100.1
  en release y Python 3.11.4. Solo bibliotecas estándar.
- Se usan los prefijos de 256, 1024, 4096 y 16 384 palabras sintéticas del
  [generador de la fase 2a](../../laboratorio/experimento_bkt.py), ocho
  letras y semilla 1729. Para cada tamaño se eligen 24 palabras después de
  las primeras 32, sin reemplazo y con semilla 1730. Se sustituye la última
  letra por un cero. Las consultas quedan fuera del diccionario.
- Se fijan de antemano P = 4, 16, 32 y presupuestos del 1, 5, 10, 25, 50
  y 100 % de N, redondeados hacia arriba y con mínimo 5. Se usa k = 5.
  No se ajustan parámetros con las consultas de evaluación. Los métodos
  rotan su orden de ejecución entre tamaños.
- Cada configuración se ejecuta en un proceso con un índice por lote.
  Se excluye una vuelta de calentamiento y se miden cinco repeticiones
  de las mismas 24 consultas. El p95 es el valor 114 de 120 ordenados.
  Los tiempos de consulta excluyen carga, construcción, CSV y Python.
  La memoria del índice suma la capacidad de sus vectores y excluye datos
  y temporales. Se registra por separado el pico de memoria residente
  entre procesos hijos mediante `getrusage`.

### Resultados y límites

Con 16 384 palabras y 32 referencias, verificar 1639 candidatos produjo
un recall@5 medio de 0,6167 y una mediana de 0,6183 ms. El barrido tardó
1,0505 ms. Con 4096 candidatos el recall subió a 0,8167 y la mediana a
1,1167 ms. Las comparaciones de permutaciones y el mantenimiento del
montículo también cuestan tiempo. Al verificar todas las líneas se
recuperaron los mismos vecinos en el mismo orden que el barrido.

Una segunda ejecución desde una exportación limpia reprodujo los conteos
y la calidad de las 76 series y el tamaño y conteos de los 12 índices.
Para los dos presupuestos anteriores midió 0,7591 y 1,4416 ms, frente a
1,2951 ms del barrido. Los tiempos varían entre ejecuciones.

Las referencias dependen del orden de entrada. Las palabras aleatorias de
longitud fija generan muchos empates en Levenshtein y las consultas están
a una edición de su palabra de origen. Estas mediciones describen ese
escenario. Para elegir parámetros en otra colección haría falta separar
consultas de ajuste y evaluación y volver a medir.

Este índice compara todas las permutaciones y con vocabularios reales es más lento que los
exactos. El [índice invertido](../fase3b3/permutantes.md) evita ese recorrido.

## Pruebas y lecturas

El [oráculo de Rust](../../tests/permutants.rs) obtiene las posiciones
contando cuántas referencias preceden a cada una. Contrasta todos los
presupuestos de 1 a 10 en 10 órdenes de entrada, 4 cantidades de referencias,
7 consultas y 6 modos o límites. Las [pruebas de integración](../../tests/test_integration.py)
verifican el CSV, los duplicados, el diccionario vacío y los datos del visor.

La idea de comparar el orden de las referencias es de la [tesis doctoral de Karina
Figueroa](https://repositorio.uchile.cl/handle/2250/102909), dirigida por Gonzalo Navarro y Edgar Chávez.
Los tres la publicaron en [Effective Proximity Retrieval by Ordering
Permutations](https://pubmed.ncbi.nlm.nih.gov/18617721/). Esta implementación
usa la Rho de Spearman, como se explica arriba.
La selección determinista de las primeras referencias y los presupuestos
son decisiones del laboratorio.
