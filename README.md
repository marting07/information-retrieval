# Recuperación de información

Laboratorio para medir el costo y la calidad de la búsqueda por proximidad en
texto. Comenzamos con un diccionario de palabras y avanzamos hacia colecciones
de documentos. Consulta la [ruta de estudio](ROADMAP.md) y el
[protocolo experimental](docs/experimentos.md).

## Explorador visual

Con Rust y Python instalados como se indica abajo, ejecuta desde la raíz del repositorio

```sh
python3 -B -m laboratorio.visualizar --abrir
```

![Orden de las referencias para palo y comparación con sus tres vecinos exactos](docs/fase3/visor.png)

Pulsa **Reproducir** o usa las flechas ← y →. El ejemplo inicial busca los
tres vecinos de **palo** usando permutantes. Al terminar, cambia **Candidatos**
de 3 a 5. Observa cuándo aparece **gato** y cómo cambia el recall. Selecciona
las tarjetas para comparar la misma consulta con el barrido, BKT, FQT y FHFQT.

El archivo generado en `results/visor.html` se puede abrir sin conexión. El botón
**Ver resultados medidos** abre las [mediciones a escala](docs/fase3b5/README.md).
Contiene recorridos de tres diccionarios sintéticos, con consultas y parámetros
predefinidos. La [guía del visor](docs/fase3/README.md#recorrido-interactivo)
explica cada paso. Para consultas libres usa la terminal.

## Fase 1 · Buscar palabras

El [ejercicio resuelto](docs/fase1/README.md) explica la distancia de Levenshtein,
la búsqueda por radio y los k vecinos más cercanos. El motor calcula cada distancia
en Rust y el cliente Python presenta las respuestas.
Consulta también el [primer experimento reproducible](docs/fase1/informe.md).

Se necesita Rust estable con Cargo (edición 2024, Rust 1.85 o posterior)
y Python 3.11 o posterior. Si instalaste rustup mediante Homebrew en macOS,
actívalo en esta terminal con `export PATH="$(brew --prefix rustup)/bin:$PATH"`.
Los ejemplos se ejecutan desde la raíz del proyecto.

```sh
cargo build --locked --offline
printf 'casa\n' | python3 -B -m laboratorio.buscar ./target/debug/proximidad ejemplos/palabras.txt radio 1
printf 'casa\n' | ./target/debug/proximidad knn 2 ejemplos/palabras.txt
```

Con radio 1 se recuperan **casa** (0), **casas** (1) y **cosa** (1).
Con dos vecinos se conservan **casa** y **casas**. En el empate gana la línea
anterior del diccionario. Para introducir una palabra de forma interactiva,
ejecuta el comando de Python sin la tubería inicial. Para procesar un lote,
envía una consulta por línea. La [arquitectura](docs/arquitectura.md)
describe el formato CSV y cómo se conservan las consultas sin resultados.

Añade `--filtrado` para omitir las palabras cuya [longitud](docs/fase1/README.md#barrido-con-filtro-de-longitud)
ya las descarta. Devuelve los mismos vecinos con menos distancias.

## Fase 2a · Buscar con un árbol BK

El [árbol BK](docs/fase2a/README.md) descarta ramas por desigualdad triangular.
Activa `--bkt` para construir el índice una vez por lote. Sin esta opción se
mantiene el recorrido exhaustivo.

```sh
printf 'casa\n' | ./target/debug/proximidad --bkt radio 1 ejemplos/palabras.txt
printf 'casa\n' | python3 -B -m laboratorio.buscar --bkt ./target/debug/proximidad ejemplos/palabras.txt knn 2
```

En el ejemplo, ambas consultas evalúan tres de las cuatro palabras. El
[informe comparativo](docs/fase2a/informe.md) muestra cuándo se amortiza el
costo de recorrer el árbol y cuándo conviene el recorrido exhaustivo.

## Fase 2b · Compartir un pivote por nivel

El [árbol de consultas fijas](docs/fase2b/README.md) reutiliza la distancia
a un pivote en todos los nodos de su nivel. La opción `--fqt B` limita a B
las cadenas distintas por hoja. Prueba el ejemplo con capacidad 1.

```sh
printf 'ab\n' | ./target/debug/proximidad --fqt 1 radio 1 ejemplos/fqt.txt
printf 'ab\n' | python3 -B -m laboratorio.buscar --fqt 1 ./target/debug/proximidad ejemplos/fqt.txt knn 2
```

El radio 1 devuelve **ab**, **aa**, **ac** y **bb**. La consulta de dos vecinos
devuelve **ab** y **aa**. Consulta el [informe de la fase 2b](docs/fase2b/informe.md)
para comparar el barrido, el BKT y tres capacidades del FQT.

## Fase 2c · Fijar la altura

El [FHFQT](docs/fase2c/README.md) utiliza H pivotes compartidos y coloca todas
las hojas a profundidad H. Prueba el mismo ejemplo con dos niveles de pivotes.

```sh
printf 'ab\n' | ./target/debug/proximidad --fhfqt 2 radio 1 ejemplos/fqt.txt
printf 'ab\n' | python3 -B -m laboratorio.buscar --fhfqt 2 ./target/debug/proximidad ejemplos/fqt.txt knn 2
```

En radio 1, la altura 1 exige comprobar cinco candidatos y la altura 2 exige
cuatro. Ambas devuelven **ab**, **aa**, **ac** y **bb**. El [informe de la fase
2c](docs/fase2c/informe.md) compara candidatos, memoria y latencia.

## Fase 2d · Guardar el árbol como arreglo

El [FQA](docs/fase2d/README.md) contiene lo mismo que el FHFQT en filas ordenadas, sin
nodos. Usa `--fqa H` con las mismas alturas.

```sh
printf 'ab\n' | ./target/debug/proximidad --fqa 2 radio 1 ejemplos/fqt.txt
printf 'ab\n' | python3 -B -m laboratorio.buscar --fqa 2 ./target/debug/proximidad ejemplos/fqt.txt knn 2
```

## Fase 3 · Buscar por permutaciones

La opción `--permutantes P B` elige P referencias y verifica hasta B candidatos.
En esta [búsqueda aproximada](docs/fase3/README.md) pueden faltar vecinos. Las
distancias devueltas siempre son distancias reales de Levenshtein.

```sh
printf 'palo\n' | python3 -B -m laboratorio.buscar --permutantes 3 3 ./target/debug/proximidad ejemplos/animales.txt knn 3
printf 'palo\n' | ./target/debug/proximidad --permutantes 3 5 knn 3 ejemplos/animales.txt
```

La opción `--invertido M K B` evita comparar todas las permutaciones. La
[guía de permutantes](docs/fase3b3/permutantes.md) la mide con un millón de palabras.

El [informe de la fase 3](docs/fase3/informe.md) compara recall@5, número de
distancias, latencia y memoria con distintos presupuestos.

## Fase 3b.1 · Un millón de palabras por idioma

El [primer estudio bilingüe](docs/fase3b1/README.md) compara el árbol BK y el
barrido con listas de frecuencia de subtítulos en español e inglés. Consulta
[los resultados agregados](docs/fase3b1/informe.md) sin descargar los corpus.

Para reproducirlo, selecciona una carpeta fuera del repositorio. Solo el comando
con `--descargar` necesita red. La preparación usa Python 3.11 como referencia.

```sh
cargo build --release --locked --offline
python3 -B -m laboratorio.corpus ../corpus-3b --descargar
python3 -B -m laboratorio.experimento_corpus ./target/release/proximidad ../corpus-3b results/fase3b1
```

## Fase 3b.2 · Escalabilidad

El [estudio de escalabilidad](docs/fase3b2/README.md) comparó barrido y BKT con 5 600
bloques reanudables. También hay un [piloto de los siete tamaños](docs/fase3b2/piloto.md).

## Fase 3b.3 · Comparar los métodos exactos

La [fase 3b.3](docs/fase3b3/README.md) repite la matriz con barrido, barrido filtrado, BKT y
FQA. Los índices tuvieron menor mediana en las [112 combinaciones](docs/fase3b3/resultados.md).
Con el motor actual, más rápido, casi empatan con el barrido filtrado en radio 3. Los [permutantes con índice invertido](docs/fase3b3/permutantes.md)
son más rápidos desde radio 2, pero omiten algunos vecinos. Para empezar con dos bloques y consultar el avance sin medir de nuevo, ejecuta

```sh
python3 -B -m laboratorio.escala ./target/release/proximidad ../corpus-3b ../escala/metodos.sqlite --limite 2
python3 -B -m laboratorio.escala ./target/release/proximidad ../corpus-3b ../escala/metodos.sqlite --estado --informe results/metodos
```

Repite la primera orden para continuar. Cada límite cuenta bloques nuevos.
Sin límite, el proceso recorre todo lo pendiente y puede tardar cerca de un día.
Abre `results/metodos/escala.html` para ver las series terminadas. El primer
punto del perfil completo aparece al confirmar diez bloques.

## Fase 3b.4 · Distribución de distancias

La [fase 3b.4](docs/fase3b4/README.md) muestra que las distancias entre palabras se concentran y
que por eso los índices descartan poco con radio 3.

## Fase 4a · Buscar documentos por términos

La [fase 4a](docs/fase4a/README.md) ordena documentos con un índice invertido, TF-IDF y BM25. Cada
línea del archivo es un documento.

```sh
printf 'espacios métricos\n' | ./target/debug/proximidad documentos bm25 3 ejemplos/documentos.txt
```

## Fase 4b · Documentos parecidos

La [fase 4b](docs/fase4b/README.md) recibe la línea de un documento y encuentra los más parecidos con vectores TF-IDF y coseno.

```sh
printf '1\n' | ./target/debug/proximidad parecidos 3 ejemplos/documentos.txt
```

## Fase 4c · Copias y versiones editadas

La [fase 4c](docs/fase4c/README.md) encuentra las parejas de documentos que comparten secuencias de palabras. Recibe el largo
de la secuencia y el Jaccard mínimo.

```sh
./target/debug/proximidad copias 3 0.2 ejemplos/copias.txt
```

## Fase 5 · kd-tree

La [fase 5](docs/fase5/README.md) reduce cada documento a pocas coordenadas y busca sus vecinos con un kd-tree. Muestra desde
qué dimensión deja de ayudar.

```sh
printf '1\n' | ./target/debug/proximidad vectores kdtree dispersion 2 3 ejemplos/documentos.txt
```

## Fase 6 · MinHash y LSH

La [fase 6](docs/fase6/README.md) busca las mismas parejas que la fase 4c, pero solo verifica las que coinciden en parte de una
firma corta. Recibe el largo de la secuencia, el Jaccard mínimo, las bandas y las filas.

```sh
./target/debug/proximidad minhash 3 0.2 16 2 ejemplos/copias.txt
```

## Fase 7 · Grafos de vecinos

La [fase 7](docs/fase7/README.md) une cada documento con otros parecidos y busca saltando entre ellos. Recibe los vecinos candidatos, los
grados de k-NN, los resultados por consulta y los presupuestos de documentos visitados.

```sh
printf 'espacios métricos\n' | ./target/debug/proximidad grafos 3 2 3 4,5 ejemplos/documentos.txt
printf 'espacios métricos\n' | ./target/debug/proximidad nsw 2 4 orden 3 4,5 ejemplos/documentos.txt
```

El segundo construye un [grafo NSW](docs/fase7/nsw.md), con 2 enlaces y 4 visitas por inserción.

## Verificación local

```sh
cargo fmt --check
cargo clippy --locked --offline --all-targets -- -D warnings
cargo test --locked --offline
cargo build --locked --offline
python3 -B -m unittest discover -s tests -v
```

Para probar el lector y la preparación de datos sin el motor ni acceso a la red, usa

```sh
python3 -B -m unittest discover -s tests -p test_csv.py -v
python3 -B -m unittest discover -s tests -p test_corpus.py -v
python3 -B -m unittest discover -s tests -p test_escala.py -v
```

Lee la [guía de contribución](AGENTS.md) y la [política de seguridad](SECURITY.md)
antes de preparar una entrega.
