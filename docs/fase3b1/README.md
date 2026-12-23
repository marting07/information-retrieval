# Fase 3b.1 · Un millón de formas por idioma

¿Ahorrar cálculos de Levenshtein basta para reducir la latencia? El
[informe](informe.md) compara el [barrido](../fase1/README.md) con el
[árbol BK](../fase2a/README.md) en vocabularios de subtítulos de igual tamaño.
Estas guías describen los algoritmos, sus costos y ejemplos resueltos.

## Datos y atribución

Usamos las listas completas de [FrequencyWords de Hermit Dave](https://github.com/hermitdave/FrequencyWords/tree/525f9b560de45753a5ea01069454e72e9aa541c6)
para [español](https://github.com/hermitdave/FrequencyWords/blob/525f9b560de45753a5ea01069454e72e9aa541c6/content/2018/es/es_full.txt)
e [inglés](https://github.com/hermitdave/FrequencyWords/blob/525f9b560de45753a5ea01069454e72e9aa541c6/content/2018/en/en_full.txt),
derivadas de OpenSubtitles 2018 de OPUS. El contenido y las listas adaptadas
conservan la licencia [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
El [preparador](../../laboratorio/corpus.py) fija la revisión, los tamaños y
las huellas SHA-256. Guarda la atribución y los cambios junto a las listas.
Mantén originales, derivados, consultas e índices fuera de Git según la
[política de seguridad](../../SECURITY.md).

1. Leer cada forma y su frecuencia positiva. Aplicar `casefold` y luego NFC.
2. Conservar cadenas de 2 a 32 letras latinas. El filtro admite la ñ y las
   vocales acentuadas. Descarta números, guiones y apóstrofos, lo que afecta
   especialmente a las contracciones inglesas.
3. Sumar los conteos de las formas que quedan iguales. Ordenar por frecuencia
   descendente y, en empates, por secuencia de escalares Unicode. Exportar
   una forma por línea UTF-8 con terminador LF, sin la frecuencia.

Por ejemplo, si «NIÑO» aparece cuatro veces y «niño» con tilde combinante
aparece dos, ambas filas aportan seis apariciones a «niño». «nino» queda aparte.

| Perfil antes de recortar | Español | Inglés |
| --- | ---: | ---: |
| Filas originales | 1 202 520 | 1 656 996 |
| Excluidas por caracteres | 183 736 | 581 046 |
| Excluidas por longitud después del filtro | 79 | 87 |
| Filas fusionadas | 71 | 732 |
| **Formas distintas** | **1 018 634** | **1 075 131** |
| Apariciones que representan | 403 890 667 | 648 424 628 |
| Formas con una sola aparición | 444 291 | 518 275 |
| Formas con letras fuera de ASCII | 197 341 | 47 833 |
| Longitud media por forma | 8,413 | 7,979 |

Las listas incluyen nombres, interjecciones, errores y palabras de otros
idiomas. Miden uso en subtítulos. No estiman el tamaño del léxico de una lengua.

## Reproducción

Motor y scripts del [commit c97c8a6](https://github.com/marting07/information-retrieval/commit/c97c8a6f77aa67ab35adf8a1792945958cd0b657).
Medimos en Apple M2 Pro con 16 GiB, macOS 26.5.2, Rust 1.100.1 en perfil
`release` y Python 3.11.4 con Unicode 14.0.0. Desde la raíz del proyecto, usa
una carpeta externa nueva en un sistema de archivos que admita enlaces duros.

```sh
cargo build --release --locked --offline
python3 -B -m laboratorio.corpus ../corpus-3b --descargar
python3 -B -m laboratorio.corpus ../corpus-3b
python3 -B -m laboratorio.experimento_corpus ./target/release/proximidad ../corpus-3b results/fase3b1
```

La segunda orden descarga unos 35 MB si faltan los originales. La tercera
repite la preparación sin red. El proceso rechaza archivos que difieran de las
huellas de referencia. Si cambia la normalización, revisa la versión de Unicode.
El archivo externo `manifest.json` registra tamaños, frecuencias, longitudes,
origen y huellas. Compara `results/fase3b1/informe.md` con el [informe](informe.md)
usando los contadores deterministas, sin exigir tiempos idénticos.

## Protocolo del piloto

- Tomar el millón más frecuente de cada idioma. Para elegir consultas, barajar
  los índices de las primeras 100 mil formas con `random.Random(1730)` y usar
  palabras de 6 a 12 letras. Alternar 12 presentes y 12 omisiones sintéticas
  de una letra interior a partir de otras palabras. Rechazar omisiones repetidas
  o presentes en el millón. La distancia mínima debe ser 0 o 1, respectivamente.
  No se ajustaron parámetros con estas consultas.
- Barajar el millón con semilla 1729 antes de construir el árbol. Comparar
  radio inclusivo 1 y cinco vecinos con Levenshtein en escalares Unicode.
  Desempatar por línea del archivo barajado. Exigir los mismos identificadores,
  formas, distancias y orden que el barrido, también en el calentamiento.
- Ejecutar un proceso por método, idioma y modalidad. Alternar qué método
  comienza entre combinaciones. Calentar con el lote de 24 y repetirlo tres
  veces por proceso. Son 72 mediciones por método y combinación. El p50 es
  la mediana y el p95 ocupa la posición 69 de 72 en orden ascendente.
- Medir la búsqueda en Rust sin carga, construcción, CSV ni Python. Distinguir
  la capacidad reservada por el árbol del máximo de memoria residente de
  los procesos hijos observado con `getrusage`. Una rama descartada puede
  contener muchos nodos. Estimar la amortización dividiendo el tiempo de
  construcción por el ahorro medio positivo y redondear hacia arriba.

## Qué se repitió y qué cambió

La réplica se ejecutó desde una copia limpia del commit indicado, con otra
descarga y compilación. Coincidieron los archivos normalizados byte a byte,
los resultados del árbol frente al barrido en cada ejecución y los conteos
agregados de distancias y ramas. La tabla compara las razones entre medianas.
Un valor mayor que 1 favorece al árbol.

| Idioma | Consulta | Primera ejecución | Réplica | p50 de la réplica en ms, barrido / BKT |
| --- | --- | ---: | ---: | ---: |
| Español | Radio 1 | 13,25× | 12,71× | 90,423 / 7,114 |
| Inglés | Radio 1 | 8,48× | 7,58× | 75,348 / 9,946 |
| Español | 5 vecinos | 1,75× | 1,68× | 90,825 / 53,932 |
| Inglés | 5 vecinos | 0,82× | 0,83× | 75,954 / 91,124 |

Con radio 1 el árbol ahorró al menos el 98 % de las distancias en ambos
idiomas. En la primera ejecución, construirlo se recuperaría en unas 26
consultas en español y 27 en inglés si se mantuviera el ahorro medio.

Con cinco vecinos, el radio de poda depende de los candidatos encontrados.
En inglés se evitó el 83,50 % de las distancias y aun así ganó el barrido.
En español mejoró la mediana pero empeoró el p95. El recorrido del árbol
también tiene costo. Este piloto no aísla sus causas ni permite atribuir
la diferencia al idioma.

Son 24 consultas distintas por idioma, repetidas en ambos modos, con un único
orden de inserción. Los errores son artificiales. Para la [fase 3b.2](../../ROADMAP.md)
quedan más consultas independientes, distintos tamaños y varias semillas.
