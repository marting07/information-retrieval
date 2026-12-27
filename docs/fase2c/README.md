# Fase 2c · Árbol de consultas fijas de altura fija

¿Qué ganamos al aplicar un pivote más a todas las ramas? El **FHFQT**
(*Fixed-Height Fixed-Queries Tree*, también llamado FHQT) comparte un
pivote por nivel como el [FQT](../fase2b/README.md). En el FQT se deja
de dividir una rama cuando cabe en una hoja. En el FHFQT se elige una
altura H y se prolongan todas las ramas hasta esa profundidad. Cada hoja
agrupa las cadenas con la misma secuencia de H distancias a los pivotes.

[Motor](../../src/fqt.rs) · [Pruebas](../../tests/fhfqt.rs) · [Mediciones](informe.md)

## Recorrido interactivo

Ejecuta `python3 -B -m laboratorio.visualizar --abrir` desde la raíz. Elige
**Pivotes compartidos** y **FHFQT**. En el [diccionario](../../ejemplos/fqt.txt)
**aa, ab, ac, bb, cc**, consulta **ab** con radio 1 y altura 2.

![Paso 6 del FHFQT con el descarte de cc y la rama unitaria de aa](visor.png)

1. Con **Altura 1**, el pivote es **aa**. Su distancia a la consulta vale 1.
   Las aristas 0, 1 y 2 pasan el filtro. Se comprueban las cinco palabras.
2. Con **Altura 2**, el pivote del nivel 1 es **ab**. En el paso 2 se
   calcula su distancia a la consulta, que vale 0. En el paso 5 se reutiliza
   ese valor para la rama derecha. El paso 6 descarta **cc** porque
   |0 − 2| = 2 > 1.
3. Avanza al paso 8. Incluso la rama izquierda, con solo **aa**, pasa por
   **ab**. Pulsa la tarjeta **FQT · Hoja 1**. La misma rama termina un
   nivel antes. Los dos índices devuelven los mismos vecinos.
4. Prueba **k vecinos** con k = 1. Sigue el cambio de radio al encontrar
   **ab** y observa cuándo se descartan las ramas pendientes.

| Palabra | d a aa | d a ab | Decisión con H = 2 y radio 1 |
| --- | ---: | ---: | --- |
| aa | 0 | 1 | Recuperar de caché, distancia 1 |
| ab | 1 | 0 | Recuperar de caché, distancia 0 |
| ac | 1 | 1 | Calcular, distancia 1 |
| bb | 2 | 1 | Calcular, distancia 1 |
| cc | 2 | 2 | Podar antes de visitar la hoja |

Se construyen nueve nodos con diez evaluaciones. La consulta hace dos
cálculos en pivotes y dos en hojas. Hay cuatro lecturas de caché, dos
en nodos internos y dos en hojas. La respuesta ordenada es **ab, aa, ac,
bb**. La distancia empata para las tres últimas y decide la línea original.

## Construcción

La [implementación](../../src/fqt.rs) agrupa las líneas idénticas y conserva
sus identificadores. Elegimos pivotes distintos de manera determinista.
En cada nivel tomamos la primera cadena de la rama más poblada que todavía
permita elegir un pivote nuevo. Los empates se resuelven por orden de creación.
Un pivote anterior quedó aislado en su arista cero y sigue solo a partir de
entonces. Omitir esas ramas al elegir el pivote permite continuar aunque
todas las ramas tengan una sola cadena. Cada rama se divide de todas formas.

```text
agrupar las N líneas en U cadenas distintas
si U = 0, devolver el árbol vacío
validar 0 ≤ H ≤ U
crear una raíz con todos los grupos
para nivel desde 0 hasta H − 1
    elegir un pivote nuevo entre las ramas activas
    para cada rama del nivel, incluso las unitarias
        agrupar sus cadenas por distancia al pivote
        crear un hijo por cada distancia observada
    avanzar al conjunto de hijos
conservar los grupos del nivel H en las hojas
```

Con H = 0 la raíz es una sola hoja. El cliente acepta esa altura como
referencia. El visor ofrece alturas de 1 a 4. Los límites de la interfaz
de terminal y el significado de los contadores se detallan en el
[contrato de búsqueda](../arquitectura.md#índice-opcional-de-la-fase-2c).

## Consulta y exactitud

Para un objeto x que baja por la arista e de un pivote p se cumple
d(x,p) = e. La desigualdad triangular garantiza que d(q,x) ≥ |d(q,p) − e|.
El máximo de esas cotas a lo largo del camino sigue siendo una cota inferior
válida. Usamos Levenshtein de costo unitario entre escalares Unicode, sin
normalización ni tolerancia numérica.

```text
iniciar caché vacía y apilar la raíz con cota 0 si existe
mientras haya nodos pendientes
    extraer un nodo y volver a comparar su cota con el radio actual
    si la cota supera el radio, descartar la rama
    si es interno
        calcular d(q,p) solo en la primera visita al nivel
        para cada arista e calcular máximo(cota heredada, |d(q,p) − e|)
        descartar cotas mayores al radio y seguir con la menor pendiente
    si es hoja
        para cada grupo recuperar la distancia del pivote o calcularla
        ofrecer sus identificadores admisibles al conjunto de resultados
devolver los resultados por distancia y luego por línea
```

En k vecinos el radio empieza en infinito y pasa a la distancia del peor
resultado al reunir k identificadores. Solo puede disminuir. La igualdad
se conserva porque un empate puede mejorar la línea elegida. Cada consulta
usa su propia caché. La búsqueda puede terminar antes de evaluar H pivotes
si se descartan todas las ramas de un nivel.

## Costos

Sea L la longitud máxima de las cadenas incluida la consulta, M los nodos
y U el número de cadenas distintas. Se calculan exactamente U × H distancias
durante la construcción de un árbol no vacío. Hay a lo sumo L + 1 etiquetas
por nodo. Con el agrupamiento inicial por tabla de dispersión, el tiempo
esperado es O(N(L+1) + UH(L+1)²). La memoria persistente del índice es
O(N + M) más una copia de las cadenas distintas, con M ≤ 1 + UH. Las cadenas de nodos con un único hijo pueden
hacer costosas las alturas grandes.

Si se evalúan P pivotes, se comprueban C grupos en hojas y R de esos grupos
ya eran pivotes, el costo exacto en distancias es P + C − R ≤ U. Con A
aristas examinadas, I identificadores ofrecidos y K resultados retenidos,
el tiempo es O((P+C−R)(L+1)² + A + C + I log(K+2) + L + 1). El espacio
auxiliar es O(M + H + L + K) en el peor caso. El visor guarda además los
vecinos de cada paso para reproducir ejemplos pequeños.

## Experimento reproducible

[Informe completo](informe.md) · [Generador](../../laboratorio/experimento_fhfqt.py)

```sh
cargo build --release --locked --offline
python3 -B -m laboratorio.experimento_fhfqt ./target/release/proximidad results/fase2c
```

- Motor y generador en la revisión `93ff340`. Apple M2 Pro, 16 GiB, macOS
  26.5.2, Rust 1.100.1 en release y Python 3.11.4.
- El [generador sintético del proyecto](../../laboratorio/experimento_bkt.py)
  toma prefijos de 256, 1024, 4096 y 16 384 palabras de ocho letras con
  semilla 1729. Las 24 consultas iniciales sustituyen el último carácter
  de cada una de las primeras 24 palabras por un cero. Se repite el tamaño
  mayor con 24 palabras del resto elegidas con semilla 1730 y la misma
  sustitución. El control evita consultar solo el prefijo.
- Fijamos las alturas 1, 4, 8 y 16 y la capacidad 4 del FQT antes de medir.
  Sin ajuste sobre el control. Los seis métodos, incluido el barrido, rotan
  su orden de ejecución. Se mide radio 0, 1, 2 y cinco vecinos.
- Cada proceso construye un solo índice, calienta con 24 consultas y repite
  el lote cinco veces. Se compara cada lista ordenada con el barrido, sin
  tolerancia. Se miden 120 búsquedas por serie y 2400 por método. El p95
  es la observación 114 en orden ascendente. El tiempo excluye la lectura,
  la construcción, la escritura del CSV y el cliente Python.
- Se informa la capacidad de los vectores persistentes del índice sin el
  diccionario ni los temporales. El máximo de memoria residente entre
  procesos hijos se obtiene por separado con `getrusage`.

### Qué cambia con la altura

En el control de radio 1, pasar de 8 a 16 niveles redujo los candidatos
medios de 9862,0 a 6831,2. El árbol creció de 2953 a 64 135 nodos.
La memoria del índice subió de 1125,7 a 3971,0 KiB y la mediana de búsqueda
pasó de 0,9812 a 1,1070 ms. Entre los índices medidos, el FQT de capacidad
4 obtuvo la menor mediana de esa serie, 0,9046 ms.

El radio cambia la conclusión. Con radio cero las respuestas son vacías
por construcción y la altura 16 redujo la mediana a 0,0020 ms. Para cinco
vecinos, las cuatro alturas calcularon las 16 384 distancias del control y
el barrido tuvo la menor mediana. El vocabulario sintético y el orden de
elección de pivotes limitan la generalización de estos resultados.

Una segunda ejecución desde una exportación limpia reprodujo los conteos
de las 120 series y las 20 filas de construcción. Las medianas de radio 1
del control fueron 1,0535 ms para el barrido, 0,9153 ms para el FQT y
1,0406, 1,0499, 0,9730 y 1,0920 ms para las cuatro alturas en orden creciente.

## Pruebas y lecturas

Las [pruebas de estructura y búsqueda](../../tests/fhfqt.rs) comprueban
la profundidad de cada hoja, la etiqueta de cada arista y la identidad
del pivote compartido. Comparan 15 órdenes × 14 alturas × 18 consultas ×
21 configuraciones con el barrido. Las [pruebas de integración](../../tests/test_integration.py)
cubren el cliente, los errores y los recorridos completos exportados al visor.

- Ricardo Baeza-Yates y Gonzalo Navarro, [Fast Approximate String Matching in a Dictionary](https://users.dcc.uchile.cl/~gnavarro/ps/spire98.2.pdf#page=3), variante de altura fija.
- Edgar Chávez y Gonzalo Navarro, [A compact space decomposition for effective metric indexing](https://repositorio.uchile.cl/bitstream/handle/2250/124576/Chavez_E.pdf?sequence=1#page=4), revisión de índices por pivotes.
