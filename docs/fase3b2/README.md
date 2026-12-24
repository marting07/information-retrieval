# Fase 3b.2 · ¿Cuándo compensa el árbol BK?

Comparamos el [barrido](../fase1/README.md) con el [árbol BK](../fase2a/README.md)
usando el mismo motor Rust y Levenshtein sobre escalares Unicode. Queremos saber
cómo cambian el costo y la poda al aumentar el vocabulario, el radio y k.

- El [piloto](piloto.md) recorre los siete tamaños con 16 consultas por idioma.
- El [estudio completo](resultados.md) usa las 1 000 consultas de evaluación por
  idioma, los ocho tipos de búsqueda, los siete tamaños y las cinco semillas.
  No se agregan mediciones del piloto al estudio.
- El [primer corte](avance.md) se conserva como registro de los primeros 320 bloques.

**Lee los tiempos con cuidado.** Miden una versión del árbol que dispersa sus
datos en la memoria. Los conteos de distancias son válidos. Los casos en que gana
el barrido se deben a esa implementación, no al algoritmo, como explica el
[diagnóstico](#por-qué-ganaba-el-barrido).

## Reproducir o continuar

Desde la raíz del proyecto, prepara los [corpus de la fase 3b.1](../fase3b1/README.md)
de FrequencyWords de Hermit Dave, OpenSubtitles 2018, bajo [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Para los datos y las bases SQLite selecciona carpetas locales externas al repositorio.
Solo la descarga inicial necesita acceso a la red.

```sh
cargo build --offline --locked --release
python3 -B -m laboratorio.corpus ../corpus-3b --descargar
python3 -B -m laboratorio.escala ./target/release/proximidad ../corpus-3b ../escala/piloto.sqlite --perfil piloto --informe results/piloto
```

La siguiente secuencia reproduce el primer corte desde cero. Ejecuta dos
bloques, consulta el estado y añade otros 318. Sobre una base existente,
cada límite se aplica solo a bloques **nuevos**.

```sh
python3 -B -m laboratorio.escala ./target/release/proximidad ../corpus-3b ../escala/completo.sqlite --limite 2
python3 -B -m laboratorio.escala ./target/release/proximidad ../corpus-3b ../escala/completo.sqlite --estado
python3 -B -m laboratorio.escala ./target/release/proximidad ../corpus-3b ../escala/completo.sqlite --limite 318 --informe results/avance
```

Para continuar hasta terminar, omite el límite. Esta orden puede tardar horas.
Con Ctrl+C se descarta como máximo el bloque en curso. Repite la misma orden
para reanudar. No lances varios escritores en paralelo.

```sh
python3 -B -m laboratorio.escala ./target/release/proximidad ../corpus-3b ../escala/completo.sqlite --informe results/avance
```

Usa `--estado --informe results/avance` para regenerar los informes sin ejecutar
consultas, incluso desde otra terminal mientras avanza el estudio. El informe
se genera al final del comando. El progreso se confirma durante la ejecución.
Abre `escala.html` sin conexión o consulta `informe.md` y `resumen.csv`.
Solo se incluyen series que completaron todas las consultas de una semilla.

## Qué queda guardado

El [programa](../../laboratorio/escala.py) identifica cada bloque por tamaño,
semilla de inserción, idioma, modalidad, parámetro e inicio del lote. Usa SQLite
a través de la biblioteca estándar de Python. La base contiene tiempos, conteos,
orden de ejecución, costos de construcción y metadatos del protocolo. No contiene
palabras, consultas ni vecinos. El diccionario barajado se crea en una carpeta
temporal externa. Tras una terminación forzada podrían quedar archivos temporales
allí. Mantén esa carpeta y la base fuera de Git.

1. Antes de medir, comprobar la identidad del plan, ejecutable, código de
   medición, versiones de Python y sistema, arquitectura y huellas esperadas de
   ambos corpus. Verificar los archivos de entrada antes de preparar las muestras.
2. Validar las claves y las sumas SHA-256 de los bloques guardados. Saltar los
   ya confirmados. El turno del BKT depende del ordinal del bloque en la matriz
   original y se conserva aunque se interrumpa el proceso.
3. Abrir una transacción de escritura, ejecutar ambos métodos con las mismas
   entradas y comparar listas ordenadas, distancias de control y conteos.
   Guardar ambos resultados juntos solo si todo coincide. Una clave primaria
   impide duplicar la medición.
4. Usar una base nueva si cambian las condiciones del protocolo. La huella
   detecta cambios accidentales. Para proteger el avance, copiar la base con
   el proceso detenido y conservar el ejecutable original. Mantener el mismo
   equipo y carga comparable entre sesiones, pues el programa no identifica
   la máquina física.

## Diseño experimental

| Parámetro | Estudio | Piloto independiente |
| --- | --- | --- |
| Tamaños por idioma | 10, 25, 50, 100, 250 y 500 mil y un millón | Los mismos |
| Idiomas | Español e inglés, por separado | Ambos |
| Radio inclusivo | 0, 1, 2, 3 | 1 |
| k vecinos | 1, 5, 10, 20 | 5 |
| Semillas de inserción | 1729 a 1733 | 1729 |
| Consultas por idioma | 1 000 en bloques de 100 | 16 en un bloque |
| Por proceso | 8 de calentamiento y 3 repeticiones del bloque | Igual |
| Total | 5 600 bloques y 1 680 000 comparaciones medidas | 28 bloques y 1 344 comparaciones medidas |

Cada muestra es un prefijo de la lista ordenada por frecuencia. Barajamos
cada prefijo con la semilla indicada. Los conjuntos son anidados, aunque el
orden de las palabras cambia. El desempate usa el número de línea barajado.

Para cada idioma se barajan los índices del prefijo menor con semilla 314159.
Se eligen originales distintos de 6 a 12 letras y se alternan palabras presentes
y omisiones de una letra interior. Se descartan omisiones repetidas o presentes
en el millón. La distancia mínima es 0 o 1 respectivamente. Con radio 0 se
espera una lista vacía para las omisiones. Se reservan las primeras 8 consultas
para calentamiento y las 16 siguientes para el piloto. Las siguientes 1 000
son exclusivas de evaluación. El lote común favorece palabras frecuentes.
Los parámetros se fijaron sin ajustar con estas consultas.

Cada bloque lanza un proceso por método y construye el árbol una vez. No se
suman reconstrucciones al tiempo de búsqueda. Medimos en Rust sin carga, CSV
ni Python. Para cada combinación, el [informe](../../laboratorio/informe_escala.py)
agrega las observaciones de las semillas completas. Se informa la mediana y
el p95 por rango superior. Las consultas por segundo son el inverso de la
latencia media en segundos. El porcentaje de distancias evitadas compara la
media del árbol con N. Una rama podada puede contener muchos nodos.

El CSV incluye la media de los costos de construcción, el espacio reservado
por los vectores del árbol y cuántas consultas amortizarían construirlo una vez.
Se divide la construcción media entre el ahorro medio positivo y se redondea
hacia arriba. Una celda vacía indica que el ahorro no fue positivo. En macOS y
Linux se registra además el máximo residente de los procesos hijos observado
con `getrusage`, acumulado por sesión hasta cada confirmación.

## Resultados del estudio completo

Terminó el 23 de diciembre de 2026 con 5 600 bloques y 1 680 000 comparaciones
medidas. Cada respuesta del árbol coincidió con la del barrido. Esta es la razón
entre medianas, barrido entre BKT, para el millón de formas.

| Consulta | Español | Inglés | Distancias evitadas, español / inglés |
| --- | ---: | ---: | ---: |
| Radio 0 | 40 115 | 38 108 | 100,00 % / 100,00 % |
| Radio 1 | 8,90 | 6,08 | 98,29 % / 97,97 % |
| Radio 2 | 0,73 | 0,51 | 81,33 % / 78,75 % |
| Radio 3 | 0,27 | 0,21 | 56,13 % / 52,35 % |
| 1 vecino | 527 | 248 | 98,47 % / 98,24 % |
| 5 vecinos | 3,84 | 3,47 | 92,51 % / 91,10 % |
| 10 vecinos | 1,00 | 0,90 | 86,73 % / 84,90 % |
| 20 vecinos | 0,55 | 0,58 | 78,88 % / 76,75 % |

## Por qué ganaba el barrido

Con radio 2 el árbol calcula una quinta parte de las distancias y aun así tarda
más. Eso exige que cada una le cueste varias veces lo que al barrido. Los agregados
del estudio lo confirman. Este es el tiempo medio por distancia en inglés, radio 3.

| N | Barrido | BKT |
| ---: | ---: | ---: |
| 10 000 | 65 ns | 101 ns |
| 100 000 | 57 ns | 105 ns |
| 250 000 | 66 ns | 293 ns |
| 500 000 | 72 ns | 644 ns |
| 1 000 000 | 71 ns | 695 ns |

La distancia es la misma función en ambos métodos. Cambia dónde están los datos.
El barrido lee las palabras en el orden en que se reservaron. El árbol salta en
cada visita a un nodo, a su lista de aristas y a una palabra, que ocupan lugares
sin relación entre sí. Cuando el índice ya no cabe en la memoria caché, casi cada
salto espera a la memoria principal.

Para separar esa causa de la poda, medimos con el millón de formas en español,
semilla 1729 y 60 consultas de evaluación. Se usó otro equipo, un servidor Intel
Xeon de 2,1 GHz, por lo que solo interesan las proporciones. Los cuatro métodos
devolvieron los mismos vecinos y los dos árboles evaluaron las mismas distancias.

| Radio 2 | Mediana | Tiempo medio por distancia |
| --- | ---: | ---: |
| Barrido en orden | 81 ms | 91 ns |
| Barrido en orden aleatorio | 409 ms | 410 ns |
| BKT del estudio | 134 ms | 770 ns |
| Mismo BKT con nodos y palabras contiguos | 19 ms | 119 ns |

Desordenar el barrido basta para hacerlo unas cinco veces más lento. Ordenar la
memoria del árbol lo vuelve unas siete veces más rápido sin cambiar qué nodos
visita. La poda y la medición son correctas. El defecto está en la disposición
de los datos del BKT del estudio. Hasta repetir la matriz con la
[corrección](#corrección-del-árbol), estos tiempos no sirven para recomendar
cuándo preferir el barrido. El FQT también guarda nodos separados
y falta comprobar si le ocurre lo mismo.

## Corrección del árbol

El [BKT](../../src/bkt.rs) actual inserta igual que antes y luego compacta. Guarda
los nodos en preorden, con palabras, registros y aristas en vectores contiguos.
Conserva las aristas y el orden entre hermanos, así que visita los mismos nodos.

Comparamos ambos motores con un millón de formas, la semilla 1729 y las primeras
100 consultas de evaluación, sin repeticiones, en el servidor Xeon. Coincidieron
los vecinos, las distancias evaluadas y las ramas podadas de cada consulta.
Medianas en ms.

| Consulta | Español, barrido | BKT del estudio | BKT compacto | Inglés, barrido | BKT del estudio | BKT compacto |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Radio 0 | 101,8 | 0,005 | 0,005 | 98,6 | 0,006 | 0,004 |
| Radio 1 | 85,8 | 11,7 | 1,7 | 75,6 | 14,6 | 2,0 |
| Radio 2 | 131,3 | 143,4 | 19,6 | 75,7 | 182,6 | 23,9 |
| Radio 3 | 115,7 | 333,3 | 41,8 | 78,7 | 378,5 | 52,9 |
| 1 vecino | 72,2 | 1,6 | 0,15 | 99,6 | 1,8 | 0,28 |
| 5 vecinos | 82,3 | 18,0 | 3,3 | 85,0 | 30,0 | 8,8 |
| 10 vecinos | 82,9 | 84,2 | 11,0 | 73,3 | 106,1 | 17,2 |
| 20 vecinos | 95,8 | 172,8 | 18,4 | 93,7 | 200,1 | 30,9 |

El árbol compacto gana en las 16 combinaciones, también en el p95. El índice pasa
de 88 a unos 77 MiB aunque ahora incluye una copia de las palabras. Construirlo
tardó entre 3,2 y 4,7 s, frente a entre 2,8 y 4,2 s antes. El servidor es compartido
y sus tiempos varían, como muestra la columna del barrido. Con 100 000 formas y
radio 3 en español la mediana del barrido fue menor, 6,2 frente a 9,1 ms.

Falta repetir la matriz en el equipo del estudio. El cambio de motor cambia la
firma del protocolo, por lo que hace falta una base nueva.

## Comprobación y límites

Se usó el [código de la medición](https://github.com/marting07/information-retrieval/commit/35da366f925c4e4da70f7803c685b537276f846e)
en Apple M2 Pro con 16 GiB, macOS 26.5.2, Rust 1.100.1 en perfil de lanzamiento
y Python 3.11.4. Al interrumpir el segundo bloque real y volver a abrir la
base se conservó la suma del primero, se completó el segundo y la comprobación
de integridad de SQLite devolvió `ok`. Otro proceso pudo consultar el progreso.
El protocolo rechazó reutilizar la base con Python 3.14.7.

En otra extracción limpia del mismo commit, con otra compilación y otra
descarga verificada de los datos, se reprodujeron los 28 bloques del piloto.
Coincidieron las distancias, ramas descartadas, conteos de construcción,
espacio reservado del índice y orden de los métodos. La velocidad varió.

| Piloto de un millón | Razón de medianas, original | Réplica |
| --- | ---: | ---: |
| Español, radio 1 | 8,74× | 8,72× |
| Inglés, radio 1 | 11,59× | 10,10× |
| Español, 5 vecinos | 6,59× | 6,13× |
| Inglés, 5 vecinos | 4,20× | 4,09× |

La mediana del BKT mejoró en radio 1 para los siete tamaños y los dos idiomas
en ambas ejecuciones. Con cinco vecinos en inglés, en el millón de formas la
mediana favoreció al árbol, pero su p95 fue peor que el del barrido. En
[3b.1](../fase3b1/informe.md) también la mediana favorecía al barrido. Los
pilotos usan consultas distintas y aquí las originales provienen de las
primeras 10 000 formas en vez de las primeras 100 000. La réplica repite
las consultas, de modo que no añade diversidad a la muestra. Hace falta
completar la matriz antes de recomendar un tamaño de corte.

En el primer corte del estudio, con 10 000 formas, al pasar de la primera a la segunda semilla
se conservaron las huellas de los 160 bloques previos. Los 320 bloques
confirmados representan 96 000 comparaciones medidas con coincidencia exacta.
Con radio 1 la mediana favorece al BKT por un factor de 8,52 en español y
8,56 en inglés. Con 10 y 20 vecinos gana el barrido por mediana en ambos
idiomas.
