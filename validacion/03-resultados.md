# Etapa 6 — Resultados, Indicadores y Conclusiones

## Versión Final Evaluada

| Campo | Valor |
|---|---|
| Etiqueta y commit | `v3.0` = commit `96622f8` |
| Ejecuciones independientes de la versión final | `RUN02` y `RUN03`, cada una desde `docker compose down -v` |
| Viewports | Escritorio 1366 × 860 y móvil 390 × 844 emulado (Chromium 131, Playwright 1.49.1) |
| Regresión de la versión final | `RG1` interfaz 15/15, `RG2` smoke 35/35 y 41/41, e2e 119/119, contratos 34/34, resiliencia 29/29, `RG3` api.js 8/8 (`regresion/v3.0/`) |

`RUN03` quedó registrada como `v3.0-dirty`. La marca se debe a que `RUN02`, al terminar, escribió `validacion/ejecuciones.csv` y `validacion/evidencias.csv`. `git diff` no muestra cambios de código respecto de `v3.0`. Desde el protocolo 1.1, la herramienta ignora esos registros al calcular la versión.

## Evolución desde la Línea Base

| Ejecución | Versión | Ejecuciones de pruebas | Aprobadas | Fallidas | Bloqueadas / no ejecutadas |
|---|---|---|---|---|---|
| `RUN00b` | `v3.0-base` | Regresión de la Unidad 2 | Todas | 0 | 0 |
| `RUN00a` | `v3.0-base` (clon en Windows) | Arranque | — | Arranque fallido (`INC-01`) | — |
| `RUN01` | `v3.0-base-5-g40052f2` | 24 (12 pruebas × 2 viewports) | 22 | 2 (`P12` escritorio y móvil, `INC-03`) | 0 |
| `RUN02` | `v3.0` | 24 | 24 | 0 | 0 |
| `RUN03` | `v3.0` (`dirty` por los registros) | 24 | 24 | 0 | 0 |

Las ejecuciones de versiones distintas no se suman: los indicadores se calculan solo con `RUN02`, `RUN03` y la regresión de `v3.0`.

## Conteos de la Versión Final

- **Pruebas distintas planificadas:** 15. Son las fichas `P01`–`P12` y las regresiones `RG1`, `RG2` y `RG3`.
- **Repeticiones:** cada `P` tiene 4 ejecuciones (2 independientes × 2 viewports), es decir, 48 ejecuciones de recorridos críticos: 48 aprobadas, 0 fallidas, 0 bloqueadas y 0 no ejecutadas. Cada `RG` tiene 1 ejecución.
- **Consolidación:** según el protocolo, una prueba es aprobada solo si aprueba en todas sus ejecuciones. No hubo resultados intermitentes.

| Prueba | Criterio | RUN02 esc. | RUN02 móvil | RUN03 esc. | RUN03 móvil | Consolidado |
|---|---|---|---|---|---|---|
| `P01` | `CA01` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P02` | `CA02` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P03` | `CA03` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P04` | `CA04` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P05` | `CA05` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P06` | `CA06` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P07` | `CA07` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P08` | `CA08` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P09` | `CA09` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P10` | `CA10` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P11` | `CA11` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P12` | `CA12` | aprobada | aprobada | aprobada | aprobada | aprobada |

## Indicadores

Los requisitos en alcance son 15: los 13 requisitos funcionales del Caso 19 (`RF1`–`RF13`), la agregación GraphQL del Módulo 8 (`M8`) y el diseño responsivo (`RNF-R`).

| Indicador | Cálculo | Resultado | Lectura |
|---|---|---|---|
| Cobertura del diseño | Requisitos con criterio `CA` y ficha de prueba / requisitos en alcance = 9 / 15 | **60,0 %** | `RF1`, `RF2`, `RF4`, `RF5`, `RF7`, `RF8`, `RF12`, `M8` y `RNF-R` tienen criterios propios. `RF3`, `RF6`, `RF9`, `RF10`, `RF11` y `RF13` solo tienen pruebas de regresión, sin criterio de aceptación de esta evaluación. Mide planificación, no logro. |
| Ejecución del plan | Pruebas distintas con resultado aprobado o fallido / pruebas planificadas = 15 / 15 | **100,0 %** | Ninguna bloqueada ni no ejecutada. |
| Aprobación observada | Pruebas distintas aprobadas / pruebas distintas ejecutadas = 15 / 15 | **100,0 %** | 48 de 48 ejecuciones de recorridos aprobadas, sin intermitencias. |
| Logro demostrado | Requisitos cuyos criterios se cumplen con evidencia suficiente / requisitos en alcance = 9 / 15 | **60,0 %** | Los 6 requisitos sin criterio propio quedan como *parcialmente demostrados*: no cuentan como logro completo aunque su regresión apruebe. |

Estos porcentajes describen esta muestra, en este entorno. No equivalen a una probabilidad de éxito en producción.

## Análisis de lo Esperado frente a lo Observado

- **`P12` / `INC-03`.** Es el único fallo de los recorridos críticos. Se limitaba a una condición específica: `payments` detenido mientras el cliente abre el detalle de un pedido. No afectaba el flujo completo de compra. La respuesta del backend era correcta (`pago: null` con `SERVICE_UNAVAILABLE`); el defecto estaba en la pantalla, que no leía `errors`. Tras `INC5`, el aviso aparece en las 4 ejecuciones de `v3.0`.
- **`INC-01`.** Impedía que un tercero iniciara el sistema desde un clon en Windows. Afectaba la reproducibilidad, no la funcionalidad. Está corregido y comprobado con un clon nuevo.
- **`INC-02`.** Lo detectó la regresión: era una prueba que describía el contrato anterior a la separación del frontend. El criterio cambió por una decisión de arquitectura documentada, no para ocultar un fallo.
- **Persistencia.** En los 4 casos de cada ejecución, MongoDB confirma: un solo pedido por llave de idempotencia (`P06`); pedidos que siguen en `pendiente_pago` cuando el cliente intenta pagar (`P07`); y el pedido creado tras la recuperación (`P08`). La lectura en MongoDB se hace al terminar cada ejecución, por lo que refleja el estado final del pedido. Por eso el pedido de `P04` aparece `pagado`, con su historial `pendiente_pago` → `pagado`. El estado intermedio se comprueba con la lectura desde una sesión nueva dentro de la misma prueba.
- **Trazabilidad interna.** En cada recorrido, las trazas filtradas por `correlationId` muestran la secuencia completa: `auth_validation` y `route_forwarded` en el gateway, `session_validation` en `auth`, `service_call_verified` e `identity_accepted` en el servicio destino, y `db_read`/`db_write` sobre las colecciones afectadas.

## Matriz de Conclusiones

| Requisito o flujo | Afirmación | Criterio | Ejecuciones y evidencias | Resultado | Límite de validez | Riesgo pendiente | Próxima acción |
|---|---|---|---|---|---|---|---|
| `RF1`, `RF7` / `F01` | El catálogo muestra los productos y precios finales que calcula `inventory`; los no disponibles no se pueden agregar. | `CA01`, `CA02` | `RUN02`, `RUN03` × 2 viewports; `P01-*`, `P02-*` | Demostrado en el entorno evaluado | Catálogo semilla de 8 productos | Bajo | — |
| `RF1` / `F01` | Si `inventory` no responde, la pantalla lo dice y se recupera al volver el servicio. | `CA03` | `P03-*` (fases sin `inventory` y recuperado) | Demostrado | Fallo simulado deteniendo el contenedor; no se probó latencia alta | Respuesta lenta sin probar | Probar con demora controlada |
| `RF1`, `RF4` / `F04` | El pedido se crea desde la pantalla con el total del servidor y persiste. | `CA04` | `P04-*`, `P04-persistencia.json` | Demostrado | Un cliente ficticio, pago por depósito | — | — |
| `RF1` / `F04` | Un reintento después de perder la respuesta no duplica el pedido. | `CA06` | `P06-*`; `pedidosConLaMismaLlave = 1` | Demostrado | Corte simulado de una sola respuesta | Reintentos concurrentes sin probar | — |
| `RF1` / `F04` | Si `payments` no responde, no queda un pedido a medias y el flujo se recupera. | `CA08` | `P08-*` | Demostrado | Contenedor detenido | — | — |
| `RF2`, `RF8` / `F09` | El cajero confirma el pago, se emite la boleta con IVA y el pedido queda pagado. | `CA05` | `P05-*`, `P04/P05-persistencia.json` | Demostrado | Pago por depósito; Servipag no se recorrió desde la pantalla | — | — |
| `RF4` / `F09` | Un cliente no puede confirmar pagos ni modificar el estado del pedido. | `CA07` | `P07-*` (`route_denied`, estado `pendiente_pago` en MongoDB) | Demostrado | Un rol probado (cliente) | — | — |
| `RF12` / `F02`, `F05` | Sin sesión o con sesión inválida se exige ingresar, y otro cliente no obtiene un pedido ajeno. | `CA10` | `P10-*` | Demostrado | La expiración se simuló con una cookie inválida, no esperando los 15 minutos de inactividad | Vencimiento real no observado | Medir la expiración por tiempo |
| `M8` / `F05` | Mis pedidos combina `orders`, `inventory` y `payments` vía GraphQL con los permisos del cliente; rechaza consultas que exceden el costo, y una dependencia caída no se presenta como dato válido. | `CA09`, `CA11`, `CA12` | `P09-*`, `P11-*`, `P12-*`; `INC-03` | Demostrado tras `INC-03` | Límite de profundidad cubierto solo por `RG3` y `e2e` | — | — |
| `RNF-R` | Los recorridos críticos funcionan en escritorio y en móvil con el mismo backend. | Todos los `CA` en ambos viewports | 48 ejecuciones | Demostrado con emulación | Móvil emulado en Chromium; no hay dispositivo físico ni otros navegadores | Diferencias de Safari o Firefox | Repetir en un celular físico |
| `RF3` / `F06` | La anulación con motivo conserva el historial y anula el cobro. | Sin `CA` propio | `RG2` (`e2e.log`, `V15`) | Parcialmente demostrado | Solo por API; no se recorrió desde la pantalla | Pantalla sin prueba registrada | Agregar `CA` y ficha desde `mis-pedidos.html` |
| `RF5`, `RF6`, `RF11` / `F03`, `F08` | El registro (propio o asistido) valida el RUN y el correo y envía la clave temporal. | Sin `CA` propio | `RG2` (`e2e.log`), `RG1` (`ui.log`) | Parcialmente demostrado | Validador de correo y SMTP son dobles | — | Agregar `CA` y ficha de `registro.html` |
| `RF9` / `F12` | El reporte de ventas se calcula en el servidor sin datos personales. | Sin `CA` propio | `RG1`, `RG2` | Parcialmente demostrado | Una ejecución de regresión | — | Agregar `CA` |
| `RF10` / `F07`, `F08`, `F13` | Los mantenedores permiten consultar, agregar y modificar. | Sin `CA` propio | `RG1` (`ui.log`), `RG2` | Parcialmente demostrado | Una ejecución de regresión en escritorio | — | Agregar `CA` y fichas |
| `RF13` / `F11` | Despacho ve las direcciones y avanza los estados en orden. | Sin `CA` propio | `RG1`, `RG2` | Parcialmente demostrado | Una ejecución de regresión | — | Agregar `CA` |
| `F10` | El aviso de Servipag con firma válida se registra una vez. | Sin `CA` propio | `RG2` (`V8`, `V9`) | Parcialmente demostrado, limitado al contrato simulado | Doble de prueba | No acredita interoperabilidad con Servipag real | — |

## Amenazas a la Validez

- **Datos pequeños y sintéticos:** 8 productos, un cliente semilla y los clientes que crean las pruebas.
- **Emulación móvil:** viewport de 390 × 844 en Chromium con `is_mobile`. No reemplaza un dispositivo físico ni otros navegadores.
- **Dobles de prueba:** Servipag, el validador de correos y el SMTP son simulados. Las conclusiones de pago se limitan al contrato simulado.
- **Entorno local único:** un solo equipo con Windows 11 y Docker Desktop, y ejecuciones consecutivas en el mismo día. Vault corre en modo desarrollo.
- **Observador que implementó el sistema:** el mismo integrante escribió el código, los criterios y las pruebas. Se mitiga con el protocolo versionado antes de ejecutar, con la ejecución automatizada y con la conservación de los fallos (`RUN01`, `INC-01`–`INC-03`).
- **Condiciones de prueba:** el límite de solicitudes se relajó (×200) durante la validación. La caída de dependencias se simuló deteniendo contenedores, no con latencia. La sesión expirada se simuló con una cookie inválida.
- **Sin conclusiones de rendimiento:** esta evaluación no define objetivos de tiempo ni de carga.

## Conclusión Global

En la versión `v3.0`, los tres recorridos críticos (catálogo, pedido con pago, y Mis pedidos por GraphQL) funcionan de extremo a extremo desde el frontend hasta los servicios reales. Esto se comprobó en dos ejecuciones independientes y en dos viewports, con evidencia coincidente entre la interfaz, las solicitudes y respuestas, las trazas de cada contenedor y MongoDB. Los controles de permisos, idempotencia, fallo de dependencias y límites de GraphQL rechazaron lo que debían rechazar. La validación encontró tres incidencias reales y las tres quedaron corregidas y re-ejecutadas.

El logro demostrado alcanza el 60 % de los requisitos en alcance. El 40 % restante funciona en la regresión, pero no tiene criterios propios de esta evaluación, por lo que se informa como parcialmente demostrado. No se concluye nada sobre rendimiento, dispositivos físicos, otros navegadores ni el proveedor de pagos real.
