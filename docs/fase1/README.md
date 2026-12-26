# Fase 1 · Buscar palabras sin índice

¿Cuántas distancias cuesta recuperar vecinos sin descartar ningún registro?
La respuesta exacta del recorrido exhaustivo será el control para BKT, FQT y
FHFQT. El [motor](../../src/lib.rs) implementa la distancia y la selección de
resultados en Rust. El [cliente](../../laboratorio/buscar.py) muestra esos resultados.

## Un ejemplo resuelto a mano

Para la consulta **casa**, el [diccionario de ejemplo](../../ejemplos/palabras.txt)
contiene cuatro registros.

| Línea | Palabra | Transformación desde casa | Distancia | Radio 1 | 2-NN |
| ---: | --- | --- | ---: | :---: | :---: |
| 1 | casa | Ninguna | 0 | Sí | Sí |
| 2 | casas | Insertar s al final | 1 | Sí | Sí |
| 3 | cosa | Sustituir la primera a por o | 1 | Sí | |
| 4 | perro | Sustituir los cuatro caracteres e insertar uno | 5 | | |

El radio incluye el límite. Los dos vecinos más cercanos son **casa** y
**casas** porque la segunda línea precede a la tercera. En la última fila
ningún carácter de la consulta aparece en el destino. Cada uno de los cinco
caracteres de salida requiere una inserción o sustitución.

## Espacio métrico

El dominio es el conjunto de cadenas finitas de valores escalares Unicode.
Insertar, borrar o sustituir un elemento cuesta una unidad. La distancia
de Levenshtein es el menor costo de convertir una cadena en otra.

- **No negatividad e identidad.** Todos los costos son no negativos y una
  transformación de costo cero deja la cadena intacta.
- **Simetría.** Invertir una secuencia de ediciones conserva su costo.
- **Desigualdad triangular.** Concatenar las rutas óptimas de x a p y de p a y
  da una ruta válida de x a y. Por ello, d(x,y) ≤ d(x,p) + d(p,y).

Al intercambiar los argumentos se obtiene la cota que usaremos en la fase 2.
Si la diferencia absoluta entre d(q,p) y d(x,p) supera el radio, x queda
fuera de la consulta. En esta fase calculamos todas las distancias para
poder detectar errores futuros de poda.

Dos registros idénticos tienen identificadores diferentes y distancia cero.
La métrica se define sobre las cadenas. Los identificadores solo distinguen
ocurrencias y resuelven empates. Se conservan espacios, acentos y mayúsculas.
No hay normalización Unicode. Por ejemplo, la letra á precompuesta y la
secuencia a seguida de un acento combinante distan dos ediciones.

## Programación dinámica

Sea D(i,j) el costo óptimo entre los prefijos de longitudes i y j. Las
fronteras son D(i,0) = i y D(0,j) = j. La última operación permite reducir el
problema a tres prefijos más cortos.

```text
D(i,j) = mínimo de
    D(i-1,j)   + 1                 borrar
    D(i,j-1)   + 1                 insertar
    D(i-1,j-1) + [xᵢ ≠ yⱼ]        sustituir o conservar
```

Para **ca** y **co**, la última celda vale 1. La diagonal anterior vale 0
y cambiar a por o cuesta 1. Borrar o insertar desde el borde adyacente cuesta 2.

| D | ∅ | c | o |
| --- | ---: | ---: | ---: |
| ∅ | 0 | 1 | 2 |
| c | 1 | 0 | 1 |
| a | 2 | 1 | **1** |

Se coloca la cadena más corta en las columnas. Antes de sobrescribir una
celda se guarda su valor para usarlo como diagonal en la siguiente columna.
La fila se reutiliza entre registros. Para longitudes m y n, el cálculo toma
O((m+1)(n+1)) tiempo y una fila de O(min(m,n)+1) celdas. Convertir dos
entradas UTF-8 a vectores de caracteres en la función pública añade O(m+n)
espacio. El diccionario hace su propia conversión una vez durante la carga.

## Radio y vecinos

```text
para cada línea i del diccionario
    candidato ← (distancia(consulta, palabra[i]), i)
    si se solicita radio y la distancia supera el límite, continuar
    si se solicitan k vecinos y el montículo contiene k candidatos
        si el candidato mejora la raíz, reemplazarla y bajar la nueva raíz
    en otro caso, insertar el candidato y subirlo hasta restaurar el orden
extraer el máximo hacia el final hasta ordenar el arreglo
```

El montículo máximo se implementa a mano. En k-NN, tras examinar i filas,
conserva las mejores min(i,k). Una vez lleno, la raíz es la peor de las
retenidas. Si el siguiente candidato la mejora, reemplazarla conserva ese
invariante. Si no la mejora, queda fuera de las primeras k posiciones.

Ambos modos evalúan N distancias. Al costo de calcularlas se suman
O(N + h log(h+1)) para radio con h coincidencias y O(N log(t+1)) para
k-NN con t = min(k,N), además de la lectura de la consulta. El almacenamiento
de candidatos es O(h) u O(t), respectivamente. La salida se ordena por
distancia y después por número de línea. Es válido pedir más vecinos que registros.

## Distancia con límite

Para responder basta saber si una palabra queda dentro del radio t. Si no queda, su
distancia exacta no importa. Una alineación que se aparta c diagonales de la inicial
ya cuesta |c|, y volver a la diagonal donde termina cuesta otro tanto. Por eso solo se
calcula una banda de t + 1 diagonales como máximo, en vez de la tabla completa, y se
abandona en cuanto toda una fila supera t. Es la idea de [Ukkonen](https://doi.org/10.1016/S0019-9958(85)80046-2).

Con radio 3 y palabras de igual longitud bastan tres celdas por fila. Para **casa** y
**cosa** se calculan las diagonales −1, 0 y 1.

| D | ∅ | c | o | s | a |
| --- | ---: | ---: | ---: | ---: | ---: |
| ∅ | 0 | 1 | | | |
| c | 1 | 0 | 1 | | |
| a | | 1 | 1 | 2 | |
| s | | | 2 | 1 | 2 |
| a | | | | 2 | **1** |

La usan el barrido filtrado, el [BKT](../fase2a/README.md), el [FQA](../fase2d/README.md) y la
verificación de candidatos de los [permutantes](../fase3/README.md).
El barrido completo sigue calculando la tabla entera, porque sirve de control. Una
distancia abandonada cuenta como una evaluación, así que los conteos no cambian.

## Barrido con filtro de longitud

Convertir una palabra de m letras en otra de n cuesta al menos |m − n|. Si esa
cota supera el radio, la palabra no puede ser respuesta y no hace falta medirla.
En k-NN el radio es la distancia del peor vecino retenido. Con `--filtrado`, o
`buscar(..., filtrado=True)`, el barrido aplica esta regla. Al consultar **casa** con
radio 0, evita medir **casas** y **perro**, que tienen cinco letras.

Es la referencia de tiempo más justa para los índices, porque no necesita
construir nada. El barrido completo se conserva como control de las respuestas.
La columna `evaluations` cuenta solo las distancias calculadas.

Con un millón de formas de la [fase 3b](../fase3b1/README.md), semilla 1729 y 40
consultas por idioma, el filtro deja este porcentaje de distancias por calcular.

| Consulta | Español | Inglés |
| --- | ---: | ---: |
| Radio 1 | 36,72 % | 39,23 % |
| Radio 2 | 56,98 % | 60,15 % |
| Radio 3 | 72,60 % | 75,46 % |

## Validación

Las [pruebas de Rust](../../tests/metric.rs) comparan la fila reutilizada con
una enumeración recursiva de ediciones en las 15 cadenas de longitud 0 a 3
sobre el alfabeto {a, ñ}. Cubren 225 pares y 3 375 ternas. Son pruebas finitas
que complementan el argumento matemático. La selección por montículo se coteja
contra una ordenación completa en pruebas, con duplicados y valores límite.
Las [pruebas de integración](../../tests/test_integration.py) incluyen consultas
sin coincidencias, CSV, lotes, UTF-8 inválido y el ejemplo resuelto.

## Experimento reproducible

[Tabla y gráfica del ensayo](informe.md) · [Generador y medición](../../laboratorio/experimento.py)

Desde la raíz del proyecto, ejecutar en macOS o Linux para incluir la memoria
máxima. El directorio de salida queda fuera del control de versiones.

```sh
cargo build --release --locked --offline
python3 -B -m laboratorio.experimento ./target/release/proximidad results/fase1
```

- **Entorno de referencia.** Revisión del motor y generador `9875353`,
  Apple M2 Pro, 16 GiB, macOS 26.5.2, Rust 1.100.1 en perfil release y Python 3.11.4.
- **Datos.** El generador usa la semilla 1729 y 27 letras minúsculas con ñ.
  Cada registro tiene ocho caracteres. Las cuatro colecciones son prefijos
  de la misma secuencia sintética. No se usan corpus de terceros.
- **Consultas.** Cambiar la última letra de los primeros 24 registros por
  el dígito 0 garantiza un vecino a distancia 1. Se usan las mismas consultas
  para cada tamaño y modo, sin ajustar parámetros. Cada proceso carga el
  diccionario una vez, calienta con 24 consultas y repite el lote cinco veces.
- **Medición.** El reloj de Rust incluye conversión de la consulta, cálculo
  de distancias, selección y orden. Excluye lectura de consultas, salida CSV
  y Python. Se informa la mediana y el valor en la posición 114 de 120
  latencias ordenadas (p95). La carga es una muestra por proceso.
  El máximo de memoria residente corresponde a los procesos hijos de Rust
  mediante `getrusage`. Incluye el ejecutable y el diccionario. No se construye índice.

### Interpretación

Al multiplicar el diccionario por 64, la mediana aumentó unas 65 veces en
radio 1 y 62 veces en 5-NN. En ambos casos se recorrió el 100 % de los registros.
El tiempo de búsqueda creció aproximadamente en proporción al tamaño para
estas palabras de longitud fija. La pequeña diferencia entre los dos modos
no establece una ventaja general. Los datos sintéticos tienen pocas coincidencias
y no permiten extrapolar a diccionarios naturales, radios grandes o textos largos.

### Repetición desde una copia limpia

Una segunda ejecución de la misma revisión, con una caché de Cargo vacía y
sin red, regeneró la tabla y la gráfica. Para 16 384 entradas las medianas
fueron 1,0247 ms (radio 1) y 1,0265 ms (5-NN). La mayor variación relativa de
las ocho medianas fue del 16,3 % en el lote más pequeño de 5-NN, de 0,0172 a
0,0200 ms. Los conteos se mantuvieron exactos. Esta variación observada en
dos ejecuciones no constituye un intervalo de confianza.

## Lecturas

- Chávez, Navarro, Baeza-Yates y Marroquín, [Searching in Metric Spaces](https://dsl.cds.iisc.ac.in/~course/TIDS/papers/metric.pdf). Espacios métricos, radio y vecinos.
- Manning, Raghavan y Schütze, [Introduction to Information Retrieval, sección 3.3.3](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=95). Distancia de edición y programación dinámica.
