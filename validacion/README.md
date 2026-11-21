# Expediente de Validación — Evaluación 3

Integración frontend–backend de *La Chilena* y su validación basada en evidencias. Cada afirmación sigue la cadena **requisito → criterio → prueba → ejecución → evidencia → conclusión**.

| Etapa | Documento | Contenido |
|---|---|---|
| 1. Línea base y alcance | [`01-linea-base.md`](01-linea-base.md), [`inventario-flujos.csv`](inventario-flujos.csv) | Versión inicial, ficha del entorno, estado inicial (`RUN00`), dependencias reales y dobles, diagrama del recorrido, flujos con riesgo y prioridad. |
| 2. Criterios y protocolo | [`02-protocolo.md`](02-protocolo.md) | Criterios `CA01`–`CA12`, fichas `P01`–`P12`, regresión `RG1`–`RG3` y control de cambios del protocolo. |
| 3. Integración incremental | [`bitacora-integracion.csv`](bitacora-integracion.csv) | Incrementos con su commit, diferencia de contrato, cambio, prueba y estado. |
| 4. Ejecución y evidencias | [`ejecuciones.csv`](ejecuciones.csv), [`evidencias.csv`](evidencias.csv), `../evidencias/eval3/` | Registro de cada ejecución (`RUNxx`) por prueba y viewport, e índice numerado de evidencias (`E001`…) con su ruta y vínculo. |
| 5. Corrección | [`incidencias.csv`](incidencias.csv), `incidencias/` | Incidencias con evidencia de origen, causa, corrección, versión y re-ejecución. |
| 6. Resultados y conclusiones | [`03-resultados.md`](03-resultados.md), [`matriz-trazabilidad.csv`](matriz-trazabilidad.csv) | Conteos, indicadores, conclusiones por flujo, amenazas a la validez y pendientes. |
| 7. Defensa y video | [`04-defensa-y-video.md`](04-defensa-y-video.md) | Guion de la defensa y del video de evidencia por contenedor. |

## Cómo repetir la validación

```bash
python infra/scripts/make_env.py                       # solo si no existe .env
python infra/scripts/run_validacion.py RUN99 --fresh   # parte de cero, escritorio y móvil, 4 fases
```

El script borra los datos (`docker compose down -v`), construye y levanta el sistema y ejecuta `tests/recorridos.py` en cada fase. Detiene y levanta `inventory` y `payments` cuando la fase lo requiere. Al terminar, reúne en `evidencias/eval3/RUN99/<viewport>/` las capturas, las solicitudes y respuestas, las trazas de backend filtradas por `correlationId` y la lectura de MongoDB, y agrega las filas a `ejecuciones.csv` y `evidencias.csv`. Todo el proceso es automático y no requiere intervención manual.

La regresión completa de la Unidad 2 sigue disponible:

```bash
powershell -ExecutionPolicy Bypass -File infra/scripts/run-evidence.ps1
docker compose --profile tests run --rm ui-tests
node --test tests/frontend-api.test.js
```
