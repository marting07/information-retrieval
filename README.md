# Recuperación de información

Laboratorio para medir el costo y la calidad de la búsqueda por proximidad en
texto. Comenzamos con un diccionario de palabras y avanzamos hacia colecciones
de documentos. Consulta la [ruta de estudio](ROADMAP.md) y el
[protocolo experimental](docs/experimentos.md).

## Fase 0 · Probar la conexión

El comando `demo` intercambia resultados **sintéticos** entre Rust y Python.
Cada identificador produce dos filas fijas para comprobar el transporte.
La búsqueda real empieza en la fase 1.

Se necesita Rust estable con Cargo (edición 2024, Rust 1.85 o posterior)
y Python 3.11 o posterior. Si instalaste rustup mediante Homebrew en macOS,
actívalo en esta terminal con `export PATH="$(brew --prefix rustup)/bin:$PATH"`.
Los ejemplos se ejecutan desde la raíz del proyecto.

```sh
cargo build --locked --offline
./target/debug/proximidad demo ejemplo
python3 -B -m laboratorio.demo ./target/debug/proximidad ejemplo 'lote,2'
```

Salida de Rust para el primer identificador:

```csv
query_id,rank,item_id,distance,elapsed_ns,evaluations
ejemplo,1,doc-a,0,0,0
ejemplo,2,doc-b,1,0,0
```

Los dos últimos ceros indican que todavía no se ejecutó una búsqueda.
La [arquitectura](docs/arquitectura.md) describe qué significa cada campo.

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
