# Controles del repositorio

Para notificar un problema de forma privada, consulta [SECURITY.md](../SECURITY.md).
Las reglas siguientes se administran en GitHub. Clonar el código no las copia.

## Ramas y etiquetas

| Regla | Garantía |
| --- | --- |
| [Rama principal](https://github.com/marting07/information-retrieval/rules/30270534) | Exige PR, conversaciones resueltas y `unittest` de GitHub Actions con la rama actualizada. Impide borrado y cambios forzados. |
| [Firmas](https://github.com/marting07/information-retrieval/rules/30270535) | Exige commits con firma verificada en `main`. |
| [Ramas de referencia](https://github.com/marting07/information-retrieval/rules/30270538) | Impide borrar o forzar cambios bajo `baseline/` y `release/`. |
| [Etiquetas](https://github.com/marting07/information-retrieval/rules/30270540) | Impide mover o borrar etiquetas `v*` y las de `backup/` y `baseline/`. |

Las cuatro reglas están activas sin excepciones. GitHub permite trabajar a un
mantenedor único con cero aprobaciones externas obligatorias. La autorización
expresa del propietario para integrar es un paso de la guía de contribución.

## Automatización

- El token de Actions tiene lectura por defecto y no puede aprobar PR. Las
  contribuciones externas desde forks requieren autorización para ejecutar flujos.
- Las [pruebas](../.github/workflows/test.yml) ejecutan Rust y Python de forma
  independiente. El trabajo obligatorio `unittest` exige ambos resultados y
  ejecuta la integración. Una suite ausente debe hacer fallar la comprobación.
- [CodeQL](../.github/workflows/codeql.yml) analiza Rust, Python y los flujos de
  Actions en PR, en cambios de la rama principal y semanalmente. Solo su trabajo
  de análisis recibe permiso de escritura de eventos de seguridad.
- Las acciones se fijan por SHA completo. El checkout no conserva credenciales.
  [Dependabot](../.github/dependabot.yml) verifica las versiones de Actions cada
  semana. También están activas las actualizaciones de seguridad, la detección
  de secretos, la protección de envíos y la recepción privada de informes.

## Evidencia inicial

La [prueba de integración con delimitadores CSV](https://github.com/marting07/information-retrieval/actions/runs/51188364716/job/158100904126)
falló al dividir identificadores que contenían comas o saltos de línea.
GitHub mostró el control obligatorio en rojo y la PR bloqueada. La PR también
estaba en borrador. La [ejecución tras corregir el escape](https://github.com/marting07/information-retrieval/actions/runs/51188639838/job/158101875061)
pasó con los mismos casos. Al revisar una entrega, comprueba siempre el último
commit y sus ejecuciones.
