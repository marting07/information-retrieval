# Guía de contribución

Consulta [la ruta de estudio](ROADMAP.md) y la [arquitectura](docs/arquitectura.md)
antes de modificar el laboratorio. Trabaja en una entrega comprobable por vez.

## Límites de implementación

- Mantén el motor en Rust con `std`. Implementa a mano las distancias, los índices,
  la selección de candidatos y las consultas. Usa colecciones, entrada y salida
  y temporizadores de la biblioteca estándar como apoyo.
- Mantén la interfaz y el análisis en Python. Si añades paquetes para estas
  tareas, documenta las versiones. Las consultas interactivas y por lotes deben
  usar el mismo motor de Rust.
- Usa datos sintéticos para las pruebas. Sigue la [política de seguridad](SECURITY.md)
  al preparar cualquier archivo público.

## Flujo por entrega

1. Crea una rama `codex/` desde `main` actualizada y conserva el trabajo local.
2. Actualiza la guía afectada y la hoja de ruta. Para algoritmos, incluye
   las evidencias del [protocolo experimental](docs/experimentos.md).
3. Ejecuta las [verificaciones locales](README.md#verificación-local). Comprueba
   que se ejecuten pruebas reales y revisa `git diff --cached --check` y el
   contenido completo de los archivos preparados.
4. Firma los commits y abre una PR en borrador con alcance, pruebas, evidencia y
   limitaciones. Distingue entre validación local, CI e integración en `main`.
5. Comprueba la revisión vigente y espera autorización explícita del propietario
   antes de integrar. Si cambia el commit, vuelve a comprobarlo. Respeta las
   [protecciones de GitHub](docs/seguridad.md).
