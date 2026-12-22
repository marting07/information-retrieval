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

![Paso 6 del FQT, con el pivote compartido ab en violeta y la rama cc descartada en naranja](docs/fase2b/visor.png)

Pulsa **Reproducir** o usa las flechas ← y →. En el ejemplo inicial, el FQT
comparte el pivote **ab** en el paso 5 y descarta **cc** en el paso 6.
Cambia de método en las tarjetas de comparación para seguir la misma consulta
en el BKT y en el barrido. Prueba también **Palabras** con **casa** y k vecinos.

El archivo generado en `results/visor.html` se puede abrir sin conexión.
Contiene recorridos de tres diccionarios sintéticos, con consultas y parámetros
predefinidos. La [guía del visor](docs/fase2b/README.md#recorrido-interactivo)
explica las decisiones del árbol. Para consultas libres usa la terminal.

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

## Verificación local

```sh
cargo fmt --check
cargo clippy --locked --offline --all-targets -- -D warnings
cargo test --locked --offline
cargo build --locked --offline
python3 -B -m unittest discover -s tests -v
```

Para probar el lector de Python sin el motor, usa
`python3 -B -m unittest discover -s tests -p test_csv.py -v`.

Lee la [guía de contribución](AGENTS.md) y la [política de seguridad](SECURITY.md)
antes de preparar una entrega.
