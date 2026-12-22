# Protocolo de experimentación

El informe de cada algoritmo debe permitir que otra persona repita el experimento
y compruebe la conclusión. La demostración de la fase 0 solo valida el intercambio
de datos. Sus tiempos sintéticos no son mediciones de rendimiento.

## Antes de medir

1. Formular la pregunta, citar las fuentes y explicar los supuestos matemáticos.
   Incluir un ejemplo resuelto, pseudocódigo y complejidad temporal y espacial.
2. Registrar revisión del código, equipo, sistema, versiones de Rust y Python,
   perfil de compilación y comandos. Usar el perfil de lanzamiento para medir.
3. Identificar corpus, licencia, versión, preparación del texto y tamaños.
   Si los datos son sintéticos, especificar el generador y las semillas.
   Separar consultas de ajuste y evaluación.
4. Fijar métrica, tratamiento de duplicados, desempate, tolerancia numérica,
   parámetros, calentamiento y repeticiones. Usar los mismos datos para cada
   comparación. Variar un parámetro por vez cuando sea posible.

## Durante la evaluación

| Tarea | Referencia y criterio |
| --- | --- |
| Búsqueda exacta | Resolver casos a mano y comparar cada consulta indexada contra el recorrido exhaustivo. Explicar cualquier discrepancia antes de interpretar tiempos. |
| Vecinos aproximados | Dividir la cantidad de identificadores recuperados del conjunto exacto por el tamaño de ese conjunto. Si hay 10 vecinos de referencia y se recuperan 8, recall@10 = 0,80. Informar por separado las consultas sin referencia. |
| Recuperación léxica | Medir precisión entre los primeros k resultados con juicios de relevancia independientes de la puntuación del modelo. |
| Duplicados | Comparar pares sin repetir el orden. Registrar verdaderos positivos, falsos positivos y omisiones al variar el umbral. |

Registrar por separado construcción, tamaño del índice, memoria máxima y
latencia de consulta. Documentar cómo se mide la memoria. Informar mediana
y percentil 95 junto con el número de observaciones. Cuando aplique, contar
distancias, candidatos y nodos descartados. Distinguir el ahorro de distancias
del ahorro de tiempo.

## Cierre

- Conservar parámetros y resultados agregados autorizados junto a la guía.
- Regenerar tablas y gráficas en Python desde un entorno limpio y documentar
  la variabilidad observada. Nunca usar tiempos absolutos como prueba de CI.
- Explicar en qué condiciones el método mejora, empata o empeora respecto de
  la referencia, con sus limitaciones. Un resultado negativo es válido.
