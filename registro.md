# Registro de la medición en la Mac

- Equipo: Apple M2 Pro, 12 núcleos (8 de rendimiento y 4 de eficiencia), 16 GiB
- macOS 26.5.2, Rust 1.100.1, Python 3.11.4, pyarrow 27.0.0
- Código: commit 1cb0ae2181ee0b762edf074cf69c406dcde30ec6, compilado con `cargo build --release --locked --offline`
- `available_parallelism` devuelve 12, los hilos que usa la búsqueda de vecinos de los grafos k-NN y HSP
- Módulos en secuencia, con parámetros por defecto y `caffeinate`

El primer intento de la ronda 3 coincidió con otros programas pesados. Se repitió tras cinco minutos sin otros procesos pesados. `ronda3/` contiene la repetición; las tablas del primer intento no se incluyen.

Ninguna ronda quedó libre de procesos ajenos. Durante la repetición también hubo Spotlight y un proceso de Python ajeno.

## Horas

Hora local (UTC−6).

| Ronda | Módulo | Inicio | Fin | Segundos | Código |
| --- | --- | --- | --- | ---: | ---: |
| 1 | documentos | 2026-12-28 00:31:53 | 2026-12-28 00:32:31 | 38 | 0 |
| 1 | parecidos | 2026-12-28 00:32:31 | 2026-12-28 00:32:41 | 10 | 0 |
| 1 | copias | 2026-12-28 00:32:41 | 2026-12-28 00:33:09 | 28 | 0 |
| 1 | vectores | 2026-12-28 00:33:09 | 2026-12-28 00:34:23 | 74 | 0 |
| 1 | minhash | 2026-12-28 00:34:23 | 2026-12-28 00:35:10 | 47 | 0 |
| 1 | grafos | 2026-12-28 00:35:10 | 2026-12-28 00:35:51 | 41 | 0 |
| 1 | nsw | 2026-12-28 00:35:51 | 2026-12-28 00:38:21 | 150 | 0 |
| 2 | nsw | 2026-12-28 00:38:21 | 2026-12-28 00:40:57 | 156 | 0 |
| 2 | grafos | 2026-12-28 00:40:57 | 2026-12-28 00:41:43 | 46 | 0 |
| 2 | minhash | 2026-12-28 00:41:43 | 2026-12-28 00:42:33 | 50 | 0 |
| 2 | vectores | 2026-12-28 00:42:33 | 2026-12-28 00:43:50 | 77 | 0 |
| 2 | copias | 2026-12-28 00:43:50 | 2026-12-28 00:44:20 | 30 | 0 |
| 2 | parecidos | 2026-12-28 00:44:20 | 2026-12-28 00:44:30 | 10 | 0 |
| 2 | documentos | 2026-12-28 00:44:30 | 2026-12-28 00:45:04 | 34 | 0 |
| 3, primer intento | grafos | 2026-12-28 00:45:04 | 2026-12-28 00:45:52 | 48 | 0 |
| 3, primer intento | nsw | 2026-12-28 00:45:52 | 2026-12-28 00:49:13 | 201 | 0 |
| 3, primer intento | documentos | 2026-12-28 00:49:13 | 2026-12-28 00:49:45 | 32 | 0 |
| 3, primer intento | vectores | 2026-12-28 00:49:45 | 2026-12-28 00:51:01 | 76 | 0 |
| 3, primer intento | minhash | 2026-12-28 00:51:01 | 2026-12-28 00:51:52 | 51 | 0 |
| 3, primer intento | copias | 2026-12-28 00:51:52 | 2026-12-28 00:52:23 | 31 | 0 |
| 3, primer intento | parecidos | 2026-12-28 00:52:23 | 2026-12-28 00:52:34 | 11 | 0 |
| 3 | grafos | 2026-12-28 01:01:22 | 2026-12-28 01:02:05 | 43 | 0 |
| 3 | nsw | 2026-12-28 01:02:05 | 2026-12-28 01:04:40 | 155 | 0 |
| 3 | documentos | 2026-12-28 01:04:40 | 2026-12-28 01:05:12 | 32 | 0 |
| 3 | vectores | 2026-12-28 01:05:12 | 2026-12-28 01:06:34 | 82 | 0 |
| 3 | minhash | 2026-12-28 01:06:34 | 2026-12-28 01:07:26 | 52 | 0 |
| 3 | copias | 2026-12-28 01:07:26 | 2026-12-28 01:07:57 | 31 | 0 |
| 3 | parecidos | 2026-12-28 01:07:57 | 2026-12-28 01:08:07 | 10 | 0 |

## Estado por minuto

Procesos ajenos con 20 % de CPU o más en el momento de la muestra. 100 % equivale a un núcleo.

| Hora | Módulo | Energía | Bajo consumo | Carga (1 min) | Procesos ajenos |
| --- | --- | --- | ---: | ---: | --- |
| 2026-12-28 00:31:53 | ronda 1 · documentos | AC Power | 0 | 3.59 | ninguno |
| 2026-12-28 00:32:53 | ronda 1 · copias | AC Power | 0 | 2.83 | spotlightknowledged 100.0 % |
| 2026-12-28 00:33:53 | ronda 1 · vectores | AC Power | 0 | 2.47 | mds_stores 79.2 %; mediaanalysisd 26.4 % |
| 2026-12-28 00:34:54 | ronda 1 · minhash | AC Power | 0 | 2.20 | spotlightknowledged 99.9 % |
| 2026-12-28 00:35:54 | ronda 1 · nsw | AC Power | 0 | 5.69 | ninguno |
| 2026-12-28 00:36:54 | ronda 1 · nsw | AC Power | 0 | 3.92 | mediaanalysisd 188.2 % |
| 2026-12-28 00:37:54 | ronda 1 · nsw | AC Power | 0 | 2.38 | ninguno |
| 2026-12-28 00:38:54 | ronda 2 · nsw | AC Power | 0 | 2.05 | Codex (Aperitif Renderer) 66.4 %; spotlightknowledged 100.0 % |
| 2026-12-28 00:39:54 | ronda 2 · nsw | AC Power | 0 | 2.05 | ninguno |
| 2026-12-28 00:40:54 | ronda 2 · nsw | AC Power | 0 | 4.76 | node 98.2 % |
| 2026-12-28 00:41:54 | ronda 2 · minhash | AC Power | 0 | 8.09 | spotlightknowledged 99.3 % |
| 2026-12-28 00:42:54 | ronda 2 · vectores | AC Power | 0 | 4.91 | spotlightknowledged 100.0 % |
| 2026-12-28 00:43:54 | ronda 2 · copias | AC Power | 0 | 2.83 | Codex (Aperitif Renderer) 24.3 % |
| 2026-12-28 00:44:54 | ronda 2 · documentos | AC Power | 0 | 3.93 | Python 21.3 %; system_profiler 100.3 %; spotlightknowledged 99.1 % |
| 2026-12-28 00:45:54 | ronda 3, primer intento · nsw | AC Power | 0 | 10.21 | softwareupdated 72.6 %; Python 99.8 %; Python 98.3 %; spotlightknowledged 95.5 %; XProtectPluginService 69.5 % |
| 2026-12-28 00:46:54 | ronda 3, primer intento · nsw | AC Power | 0 | 15.98 | mediaanalysisd 109.3 %; mobileassetd 88.2 %; Python 97.8 % |
| 2026-12-28 00:47:54 | ronda 3, primer intento · nsw | AC Power | 0 | 9.78 | ninguno |
| 2026-12-28 00:48:54 | ronda 3, primer intento · nsw | AC Power | 0 | 6.85 | ninguno |
| 2026-12-28 00:49:55 | ronda 3, primer intento · vectores | AC Power | 0 | 3.99 | spotlightknowledged 100.0 % |
| 2026-12-28 00:50:55 | ronda 3, primer intento · vectores | AC Power | 0 | 3.13 | spotlightknowledged 99.0 % |
| 2026-12-28 00:51:55 | ronda 3, primer intento · copias | AC Power | 0 | 3.96 | mds 55.8 %; Python 83.8 %; spotlightknowledged 98.4 % |
| 2026-12-28 01:01:22 | ronda 3 · grafos | AC Power | 0 | 1.10 | ninguno |
| 2026-12-28 01:02:22 | ronda 3 · nsw | AC Power | 0 | 5.35 | Python 99.9 %; spotlightknowledged 99.0 % |
| 2026-12-28 01:03:22 | ronda 3 · nsw | AC Power | 0 | 4.56 | spotlightknowledged 99.1 % |
| 2026-12-28 01:04:22 | ronda 3 · nsw | AC Power | 0 | 3.21 | ninguno |
| 2026-12-28 01:05:22 | ronda 3 · vectores | AC Power | 0 | 2.55 | mds_stores 82.6 %; spotlightknowledged 99.1 %; Python 91.0 % |
| 2026-12-28 01:06:22 | ronda 3 · vectores | AC Power | 0 | 3.37 | mediaanalysisd 79.9 %; Python 83.8 %; spotlightknowledged 37.8 % |
| 2026-12-28 01:07:22 | ronda 3 · minhash | AC Power | 0 | 3.29 | mds_stores 69.4 %; Python 71.0 %; spotlightknowledged 99.6 % |
