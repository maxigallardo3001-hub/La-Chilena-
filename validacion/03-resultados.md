# Etapa 6 — Resultados, Indicadores y Conclusiones

## Versión Final Evaluada

| Campo | Valor |
|---|---|
| Etiqueta y commit | `v3.1` = commit `ede754d` (protocolo 1.2) |
| Ejecuciones independientes de la versión final | `RUN05` y `RUN06`, cada una desde `docker compose down -v` |
| Viewports | Escritorio 1366 × 860 y móvil 390 × 844 emulado (Chromium 131.0.6778.33, Playwright 1.49.1) |
| Regresión de la versión final | `RG1` interfaz 15/15; `RG2` smoke 35/35 y 41/41, e2e 119/119, contratos 34/34, resiliencia 29/29; `RG3` api.js 8/8, GraphQL 23/23 y `pip-audit` sin vulnerabilidades (`regresion/v3.1/`) |

## Evolución desde la Línea Base

| Ejecución | Versión | Protocolo | Ejecuciones de pruebas | Aprobadas | Fallidas | Bloqueadas / no ejecutadas |
|---|---|---|---|---|---|---|
| `RUN00a` | `v3.0-base` (clon en Windows) | — | Arranque | — | Arranque fallido (`INC-01`) | — |
| `RUN00b` | `v3.0-base` | — | Regresión de la Unidad 2 | Todas | 0 | 0 |
| `RUN01` | `v3.0-base-5-g40052f2` | 1.0 | 24 (`P01`–`P12` × 2 viewports) | 22 | 2 (`P12`, `INC-03`) | 0 |
| `RUN02` | `v3.0` | 1.0 | 24 | 24 | 0 | 0 |
| `RUN03` | `v3.0` (marcada `dirty` solo por los CSV de registro) | 1.0 | 24 | 24 | 0 | 0 |
| `RUN04` | `v3.0-3-ge97e8ba` | 1.2 | 36 (`P01`–`P18` × 2 viewports) | 34 | 2 (`P15`, `INC-04`) | 0 |
| `RUN05` | `v3.1` | 1.2 | 36 | 36 | 0 | 0 |
| `RUN06` | `v3.1` | 1.2 | 36 | 36 | 0 | 0 |

Las ejecuciones de versiones distintas no se suman. Los indicadores se calculan solo con `RUN05`, `RUN06` y la regresión de `v3.1`. `RUN02` y `RUN03` validaron `v3.0` con el protocolo 1.0 y se conservan como historia.

## Conteos de la Versión Final

- **Pruebas distintas planificadas:** 21. Son las fichas `P01`–`P18` y las regresiones `RG1`, `RG2` y `RG3`.
- **Repeticiones:** cada `P` tiene 4 ejecuciones (2 independientes × 2 viewports). En total son 72 ejecuciones: 72 aprobadas, 0 fallidas, 0 bloqueadas y 0 no ejecutadas. Cada `RG` tiene una ejecución.
- **Consolidación:** según el protocolo, una prueba se considera aprobada solo si aprueba en todas sus ejecuciones. No hubo resultados intermitentes.

| Prueba | Criterio | Flujo | RUN05 esc. | RUN05 móvil | RUN06 esc. | RUN06 móvil | Consolidado |
|---|---|---|---|---|---|---|---|
| `P01` | `CA01` | `F01` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P02` | `CA02` | `F01` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P03` | `CA03` | `F01` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P04` | `CA04` | `F04` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P05` | `CA05` | `F09` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P06` | `CA06` | `F04` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P07` | `CA07` | `F09` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P08` | `CA08` | `F04` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P09` | `CA09` | `F05` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P10` | `CA10` | `F05` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P11` | `CA11` | `F05` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P12` | `CA12` | `F05` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P13` | `CA13` | `F06` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P14` | `CA14` | `F03`, `F08` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P15` | `CA15` | `F12` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P16` | `CA16` | `F07` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P17` | `CA17` | `F11` | aprobada | aprobada | aprobada | aprobada | aprobada |
| `P18` | `CA18` | `F08` | aprobada | aprobada | aprobada | aprobada | aprobada |

## Indicadores

Los requisitos en alcance son 15: los 13 requisitos funcionales del Caso 19 (`RF1`–`RF13`), la agregación GraphQL del Módulo 8 (`M8`) y el diseño responsivo (`RNF-R`).

| Indicador | Cálculo | Resultado | Lectura |
|---|---|---|---|
| Cobertura del diseño | Requisitos con criterio `CA` y ficha de prueba / requisitos en alcance = 15 / 15 | **100,0 %** | Mide la planificación, no el logro. En `v3.0` era 60,0 % (9/15); el protocolo 1.2 agregó criterios para `RF3`, `RF6`, `RF9`, `RF10`, `RF11` y `RF13`. |
| Ejecución del plan | Pruebas distintas con resultado aprobado o fallido / pruebas planificadas = 21 / 21 | **100,0 %** | Ninguna prueba quedó bloqueada ni sin ejecutar. |
| Aprobación observada | Pruebas distintas aprobadas / pruebas distintas ejecutadas = 21 / 21 | **100,0 %** | Aprobaron las 72 ejecuciones de recorridos, sin intermitencias. |
| Logro demostrado | Requisitos cuyos criterios se cumplen con evidencia suficiente / requisitos en alcance = 14 / 15 | **93,3 %** | `RF11`, validar la existencia **real** del correo, se informa como *parcialmente demostrado*: `CA14` se cumple, pero el validador es un doble de prueba. Se demuestra que el sistema exige la verificación y bloquea las cuentas sin ella, no que un proveedor real confirme que el correo existe. |

Estos porcentajes describen esta muestra y este entorno. No equivalen a una probabilidad de éxito en producción.

## Análisis de lo Esperado frente a lo Observado

- **`INC-03` (`P12`, `RUN01`).** Con `payments` detenido, el detalle de Mis pedidos mostraba "Estado cobro: Pendiente". El backend respondía bien (`pago: null` con `SERVICE_UNAVAILABLE`), pero la pantalla no leía `errors`. Era una condición específica que no impedía comprar. Está corregido en `INC5`.
- **`INC-04` (`P15`, `RUN04`).** El reporte del 21-11 en Chile mostraba 0 pedidos aunque `ORD-2026-1122-0001` se pagó ese día a las 21:2x hora de Chile. La causa era la ventana del reporte y la fecha del correlativo, calculadas en UTC. Afecta a todas las ventas nocturnas, no solo a la prueba. Está corregido en `INC8`. En `RUN05` y `RUN06` el reporte cuenta 1 pedido en escritorio y 3 en móvil, que coinciden con los pagados en cada ejecución. La falla apareció porque `CA15` se precisó antes de ejecutar: en el ensayo, la versión anterior del criterio daba por bueno un reporte de $0.
- **`INC-01` y `INC-02`.** La primera impedía iniciar el sistema desde un clon en Windows. La segunda era una prueba que describía el contrato anterior a la separación del frontend. Ambas están corregidas con su re-ejecución.
- **Persistencia.** En las 4 ejecuciones de cada prueba, MongoDB confirma lo siguiente:
  - un solo pedido por llave de idempotencia (`P06`);
  - pedidos que siguen en `pendiente_pago` cuando el cliente intenta pagar (`P07`);
  - el pedido anulado con su motivo y su cobro `anulado` (`P13`);
  - los clientes registrados, sin cuenta para el RUN inválido (`P14`);
  - el precio restaurado (`P16`);
  - el historial completo hasta `entregado` (`P17`);
  - la cuenta de cajero sin cambio de clave pendiente (`P18`).

  La lectura en MongoDB se hace al terminar cada ejecución, por lo que refleja el estado final. Los estados intermedios se comprueban dentro de cada prueba con una lectura desde una sesión nueva.
- **Trazabilidad interna.** En cada recorrido, las trazas filtradas por `correlationId` muestran la secuencia completa:
  - en el gateway, `auth_validation` y `route_forwarded`;
  - en `auth`, `session_validation`;
  - en el servicio destino, `service_call_verified` e `identity_accepted`;
  - en las colecciones afectadas, `db_read` y `db_write`.

## Matriz de Conclusiones

| Requisito o flujo | Afirmación | Criterio | Ejecuciones y evidencias | Resultado | Límite de validez | Riesgo pendiente | Próxima acción |
|---|---|---|---|---|---|---|---|
| `RF1`, `RF7` / `F01` | El catálogo muestra los productos y precios finales que calcula `inventory`, y los productos no disponibles no se pueden agregar. | `CA01`, `CA02` | `RUN05`, `RUN06` × 2 viewports; `P01-*`, `P02-*` | Demostrado en el entorno evaluado | Catálogo semilla de 8 productos | Bajo | — |
| `RF1` / `F01` | Si `inventory` no responde, la pantalla lo informa y se recupera cuando el servicio vuelve. | `CA03` | `P03-*` | Demostrado | El fallo se simuló deteniendo el contenedor; no se probó latencia | Respuesta lenta sin probar | Probar con una demora controlada |
| `RF1`, `RF4` / `F04` | El pedido se crea desde la pantalla con el total del servidor y persiste. | `CA04` | `P04-*` | Demostrado | Un cliente ficticio | — | — |
| `RF1` / `F04` | Un reintento después de perder la respuesta no duplica el pedido. | `CA06` | `P06-*` (`pedidosConLaMismaLlave = 1`) | Demostrado | Corte simulado de una sola respuesta | Reintentos concurrentes sin probar | — |
| `RF1` / `F04` | Si `payments` no responde, no queda un pedido a medias y el flujo se recupera. | `CA08` | `P08-*` | Demostrado | Contenedor detenido | — | — |
| `RF2`, `RF8` / `F09` | El cajero confirma el pago, se emite la boleta con IVA y el pedido queda pagado. | `CA05` | `P05-*` | Demostrado | Pago por depósito; Servipag no se recorrió desde la pantalla | — | — |
| `RF4` / `F09` | Un cliente no puede confirmar pagos ni modificar el pedido. | `CA07` | `P07-*` | Demostrado | Se probó un solo rol sin permiso | — | — |
| `RF3` / `F06` | El cliente anula un pedido con motivo; el historial se conserva y el cobro queda anulado. Un pedido entregado no se puede anular. | `CA13` | `P13-*` | Demostrado | Solo se probó la anulación por el cliente | La anulación por el administrador solo tiene regresión (`e2e`) | — |
| `RF5`, `RF6` / `F03`, `F08` | El registro propio y el asistido validan el RUN y el correo, y el asistido envía la clave temporal. | `CA14` | `P14-*`, Mailpit | Demostrado | El SMTP es un doble (Mailpit) | — | — |
| `RF11` / `F03` | El correo se valida mediante una API antes de crear la cuenta. | `CA14` | `P14-*` | Parcialmente demostrado | `mailcheck-sim` es un doble: no comprueba que el correo exista de verdad | Falta un validador real o un sandbox | Integrar un sandbox del proveedor |
| `RF9` / `F12` | El reporte del día de Chile coincide con las ventas, no expone datos personales y está vedado al cajero. | `CA15` | `P15-*`; `INC-04` | Demostrado tras `INC-04` | Rango de un día con pocos pedidos | — | — |
| `RF7`, `RF10` / `F07` | Un cambio de precio en el mantenedor se refleja en el catálogo público, y un precio inválido se rechaza. | `CA16` | `P16-*` | Demostrado | Un producto | — | — |
| `RF10`, `RF12` / `F08` | El personal creado por el administrador recibe una clave temporal y debe cambiarla antes de operar. | `CA18` | `P18-*` | Demostrado | Un rol (cajero) | — | — |
| `RF2`, `RF13` / `F11` | Despacho avanza el pedido en orden hasta la entrega, y un salto de estado se rechaza. | `CA17` | `P17-*` | Demostrado | La impresión de la orden no se automatizó | — | — |
| `RF12` / `F02`, `F05` | Sin sesión o con una sesión inválida se exige ingresar, y otro cliente no obtiene un pedido ajeno. | `CA10` | `P10-*` | Demostrado | La expiración se simuló con una cookie inválida | No se observó el vencimiento real por tiempo | Medir la expiración por tiempo |
| `M8` / `F05` | Mis pedidos combina `orders`, `inventory` y `payments` con los permisos del cliente; se rechazan las consultas que superan el costo y una dependencia caída no se presenta como dato válido. | `CA09`, `CA11`, `CA12` | `P09-*`, `P11-*`, `P12-*`; `INC-03` | Demostrado tras `INC-03` | El límite de profundidad solo está cubierto por `RG3` y `e2e` | — | — |
| `RNF-R` | Todos los recorridos funcionan en escritorio y en móvil con el mismo backend. | `CA01`–`CA18` en ambos viewports | 72 ejecuciones | Demostrado con emulación | Móvil emulado en Chromium | Diferencias con Safari o Firefox | Repetir en un celular físico |
| `F10` (soporte de `RF2`) | El aviso de Servipag con firma válida se registra una sola vez. | Regresión | `RG2` (`V8`, `V9`) | Limitado al contrato simulado | Doble de prueba | No acredita la conexión con Servipag real | — |

## Amenazas a la Validez

- **Datos pequeños y sintéticos:** 8 productos, un cliente semilla y los clientes que crean las propias pruebas.
- **Emulación móvil:** viewport de 390 × 844 en Chromium con `is_mobile`; no equivale a un dispositivo físico ni a otros navegadores.
- **Dobles de prueba:** Servipag, el validador de correos y el SMTP (Mailpit) son simulados, y las conclusiones sobre ellos se limitan a su contrato.
- **Entorno local único:** un equipo con Windows 11 y Docker Desktop, con las ejecuciones consecutivas el mismo día y Vault en modo desarrollo.
- **Hora de ejecución:** `INC-04` solo se manifiesta entre las 21:00 y las 23:59 de Chile. `RUN05` y `RUN06` se ejecutaron en ese horario, lo que confirma la corrección justo en la franja que fallaba.
- **Observador que implementó:** el mismo integrante escribió el sistema, los criterios y las pruebas. Se mitiga con el protocolo versionado antes de cada ejecución, la ejecución automatizada y la conservación de todos los fallos (`RUN01`, `RUN04`, `INC-01`–`INC-04`).
- **Condiciones de prueba:**
  - el límite de solicitudes se relajó (×200);
  - la caída de dependencias se simuló deteniendo contenedores;
  - la sesión expirada se simuló con una cookie inválida.
- **Sin conclusiones de rendimiento:** esta evaluación no definió objetivos de tiempo ni de carga.

## Conclusión Global

En la versión `v3.1`, los 18 recorridos probados funcionan de extremo a extremo: catálogo, pedido, pago, Mis pedidos por GraphQL, anulación, registro, reporte, mantenedores, despacho y alta de personal. Van desde el frontend hasta los servicios reales y se comprobaron en dos ejecuciones independientes y en dos viewports, con evidencia coincidente entre la interfaz, las solicitudes y respuestas, las trazas de cada contenedor y MongoDB. Los controles de permisos, idempotencia, caída de dependencias, validación y límites de GraphQL rechazaron lo que debían rechazar.

La validación encontró cuatro incidencias reales, entre ellas un defecto de negocio (el reporte en UTC), y las cuatro quedaron corregidas y re-ejecutadas. El logro demostrado es del 93,3 %. La única limitación es `RF11`, porque la existencia real del correo depende de un proveedor simulado. No se concluye nada sobre rendimiento, dispositivos físicos, otros navegadores ni proveedores reales.
