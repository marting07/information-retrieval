# Fase 3b.5 · Explorar los resultados medidos

El explorador incluye las mediciones con vocabularios reales junto a los recorridos paso a paso. No repite ninguna:
lee las tablas publicadas en `docs`.

```sh
python3 -B -m laboratorio.visualizar --abrir
```

Pulsa **Ver resultados medidos**. El archivo también queda en `results/visor-resultados.html` y se abre sin conexión.

![Mediana de cada método con radio 3 y un millón de palabras en español](resultados.png)

## Qué se puede elegir

| Filtro | Para qué sirve |
| --- | --- |
| Medición | Elegir un experimento con sus propias condiciones. |
| Idioma, palabras y consulta | Fijar el caso que se compara. |
| Medida | Ver tiempo, distancias calculadas, construcción o memoria, según lo que se publicó. |
| Índices | Ocultar o mostrar familias de métodos. |

## Cómo leerlo

- **Costo.** El punto da el valor y la lista va de menor a mayor. Los tiempos usan un eje logarítmico. Las demás
  medidas empiezan en cero.
- **Calidad.** Los métodos aproximados aparecen con un círculo vacío y su recall. Un tiempo menor con recall menor de 100 % no
  equivale a la misma respuesta.
- **Variabilidad.** La línea va de la mediana al percentil 95, cuando se publicó. No es un intervalo de confianza. Mide
  cuánto cambian las consultas, no la incertidumbre de la medición.
- **Procedencia.** El panel lateral indica el equipo, la muestra, el código medido y la tabla original.

## Por qué no se mezclan las mediciones

Se hicieron con equipos y versiones distintas del motor. El mismo barrido filtrado con radio 3 y un millón de palabras en
español tarda 44,1 ms en la matriz y 31,7 en la medición del FQT, porque el motor cambió entre ambas. Comparar un método de una con
otro de la otra atribuiría al índice una mejora ajena. Por eso el explorador muestra una medición a la vez.

## Al publicar otra medición

La lista de mediciones y sus condiciones está en [`resultados.py`](../../laboratorio/resultados.py). El lector falla si una tabla tiene
una columna que no conoce, para no omitirla en silencio.
