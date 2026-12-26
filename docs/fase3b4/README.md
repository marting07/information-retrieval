# Fase 3b.4 · ¿Por qué los índices pierden ventaja con radio 3?

Porque las distancias entre palabras se parecen demasiado. Con un millón de formas, cerca de
nueve de cada diez quedan entre 5 y 10 ediciones de la consulta. Un índice descarta una palabra
cuando su distancia a un pivote difiere de la distancia de la consulta en más que el radio. Si casi
todas las distancias caen en una franja estrecha, un radio de 3 cubre buena parte de ella.

## Resultados

Medidos con 300 consultas y 5 000 palabras al azar por idioma y tamaño. La
[tabla completa](resultados.md) incluye los histogramas y el detalle por longitud.

La dimensión intrínseca ρ = μ² / 2σ² resume qué tan concentradas están las distancias, con media μ y
desviación σ. Crece cuando el espacio es más difícil de podar. La proponen
[Chávez, Navarro, Baeza-Yates y Marroquín](https://users.dcc.uchile.cl/~gnavarro/ps/acmcs01.2.pdf).

| Formas | Idioma | Media | Desviación | ρ |
| ---: | --- | ---: | ---: | ---: |
| 10 000 | es | 6,98 | 1,65 | 8,97 |
| 10 000 | en | 6,84 | 1,59 | 9,25 |
| 100 000 | es | 7,42 | 1,73 | 9,19 |
| 100 000 | en | 7,19 | 1,70 | 8,97 |
| 1 000 000 | es | 7,86 | 1,96 | 8,04 |
| 1 000 000 | en | 7,69 | 1,97 | 7,62 |

La muestra predice cuántas palabras deja sin descartar cada método. Se compara con la
[medición previa de la fase 3b.3](../fase3b3/README.md#medición-previa), que contó las distancias
calculadas al buscar en el millón de formas. Porcentajes, estimado y observado.

| Consulta | Longitud | 16 pivotes | 24 pivotes |
| --- | ---: | ---: | ---: |
| es, radio 1 | 35,9 · 36,4 | 0,91 · 0,918 | 0,27 · 0,239 |
| es, radio 2 | 55,8 · 56,6 | 19,4 · 20,0 | 13,4 · 13,9 |
| es, radio 3 | 71,4 · 72,3 | 51,8 · 54,2 | 45,9 · 49,7 |
| en, radio 1 | 40,2 · 40,5 | 1,63 · 1,75 | 0,46 · 0,417 |
| en, radio 2 | 61,2 · 61,8 | 27,9 · 29,5 | 18,9 · 18,7 |
| en, radio 3 | 76,3 · 77,1 | 61,1 · 64,7 | 53,3 · 54,9 |

- **Pasar de radio 1 a 3 anula casi toda la poda.** Con 24 pivotes queda por medir menos de 1 % de las
  palabras con radio 1 y cerca de la mitad con radio 3. Solo 0,2 % está de verdad a 3 ediciones o menos.
- **Más palabras no cambian el panorama.** De 10 000 a un millón de formas, lo que queda con
  radio 3 y 24 pivotes pasa de 51,5 a 45,9 % en español y de 53,4 a 53,3 % en inglés. Por eso el
  tiempo crece casi en proporción al vocabulario.
- **El idioma pesa poco.** Las medias difieren en menos de 0,25 ediciones.
- **ρ no basta para comparar longitudes.** En español sube de 6,2 con consultas de 6 letras a 29,1 con
  11, pero con 24 pivotes y radio 3 queda 48,0 % en las primeras y 20,4 % en las segundas. Una consulta
  larga está lejos de casi todas las palabras, y eso ayuda a descartarlas aunque eleve ρ.

## Cómo se midió

Las consultas son las primeras 300 del lote de la fase 3b.2. Las palabras y los 24 pivotes se toman al azar
con semilla 1729 y sin repetir. El motor calcula todas las distancias con el barrido completo, de modo que
el estudio no depende de ningún índice. Cada conteo de pivotes usa los primeros de la misma lista.

Con las semillas 1730 y 1731 y un millón de formas, lo que queda con 24 pivotes y radio 3 va de 45,9 a
50,2 % en español y de 53,3 a 58,5 % en inglés. ρ va de 8,04 a 8,19 y de 7,62 a 7,92.

```sh
cargo build --release --locked --offline
python3 -B -m laboratorio.distancias ./target/release/proximidad ../corpus-3b results/distancias.md
```

Tarda menos de un minuto. No mide tiempos de búsqueda, así que puede repetirse en cualquier equipo.

## Límites

- La comparación usa 300 consultas y pivotes al azar. La medición previa usó 100 consultas y otros pivotes.
- El BKT elige un pivote distinto en cada nodo y esta estimación no lo describe.
- Las consultas tienen de 5 a 12 letras y salen de las formas más frecuentes. Hay pocas de 11 y 12.
- Que quede media lista por medir no fija por sí solo quién gana. También cuenta el costo de cada distancia.
