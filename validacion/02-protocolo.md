# Etapa 2 — Criterios y Protocolo de Prueba

**Versión del protocolo:** 1.2. La versión 1.0 se escribió y versionó antes de `RUN01`; la 1.2 agrega `CA13`–`CA18` y `P13`–`P18` antes de su primera ejecución (`RUN04`). Cualquier cambio posterior se registra al final de este archivo, con su motivo y las pruebas que deben repetirse.

## Reglas Comunes

- **Versión y entorno:** la versión indicada en cada ejecución (`git describe`) sobre el entorno de `01-linea-base.md`.
- **Estado inicial controlado:** cada ejecución independiente parte de `docker compose down -v` y `up -d --wait` (`python infra/scripts/run_validacion.py RUNxx --fresh`). Los datos ficticios se siembran de nuevo.
- **Viewports:** cada prueba se ejecuta en escritorio (1366 × 860) y en móvil (390 × 844, emulado con Playwright: `is_mobile`, táctil, escala 2). La emulación no equivale a un dispositivo físico; el docente aceptó la emulación.
- **Ejecutor:** las pruebas las ejecuta Playwright (Chromium) desde el contenedor `ui-tests`, iniciado por el integrante. Cada recorrido empieza en el frontend (`https://localhost:8080`) y llega al gateway (`https://localhost:8443`).
- **Condición declarada:** en las ejecuciones de validación el gateway usa `RATE_LIMIT_MULTIPLIER=200`, porque cada recorrido ingresa varias veces desde la misma IP. El límite real se prueba aparte en `smoke_gateway.py`.
- **Fuentes de evidencia de cada prueba:** capturas (`*.png`); solicitudes y respuestas del navegador hacia la API, sin cookies ni tokens (`*-red.json`); trazas de backend filtradas por los `X-Correlation-Id` de esas solicitudes (`*-trazas.log`); y, cuando hay un pedido, la lectura directa en MongoDB (`*-persistencia.json`). El vínculo entre las fuentes es el `correlationId` y el número de pedido.
- **Verificación de datos independiente de la pantalla:** (a) lectura autorizada posterior desde **otra sesión** del navegador y (b) consulta de solo lectura en MongoDB con `mongosh` dentro del contenedor `mongo`, que proyecta solo identificador, estado, total, llave de idempotencia e historial.
- **Clasificación:** *aprobada* si se cumple todo el resultado esperado; *fallida* si alguna comprobación no se cumple; *bloqueada* si una precondición impide ejecutarla; *no ejecutada* si no llegó a correr o le falta una fase. Un rechazo previsto cuenta como aprobado cuando el sistema rechaza correctamente.
- **Resultados intermitentes:** una prueba de la versión final se consolida como aprobada solo si aprueba en todas sus ejecuciones (2 ejecuciones × 2 viewports). Si aprueba en unas y falla en otras, se informa como intermitente y no cuenta como aprobada.
- **Rendimiento:** esta evaluación no define objetivos de tiempo ni de carga y no saca conclusiones de rendimiento. La prueba de carga de la Unidad 2 queda solo como antecedente.
- **Restauración común:** `docker compose down -v` y `docker compose up -d --wait`. Las pruebas que detienen un servicio lo levantan al terminar su fase (`docker compose up -d --wait <servicio>`).

## Criterios de Aceptación

| Criterio | Flujo | Requisito | Criterio observable |
|---|---|---|---|
| `CA01` | `F01` | RF1, RF7 | La pantalla del catálogo muestra los 8 productos que devuelve `GET /api/v1/products` y, para cada uno, el `finalPrice` de esa misma respuesta. |
| `CA02` | `F01` | RF5, RF7 | Un producto con `available: false` aparece con el botón deshabilitado. La promoción para registrados (carne a $3.150) aparece solo con sesión de cliente; el visitante ve $3.500. |
| `CA03` | `F01` | RF1 | Con `inventory` detenido, la pantalla muestra un mensaje de servicio no disponible y ninguna tarjeta de producto, sin presentarlo como "no hay productos". Al volver el servicio, el catálogo se recupera con una recarga. |
| `CA04` | `F04` | RF1, RF4 | Al confirmar el carrito, la pantalla muestra el número de pedido y el total que calcula el servidor (2 de pino + 1 de carne = $8.150). Una sesión nueva lee el mismo pedido en `pendiente_pago` con el mismo total, y MongoDB lo contiene. |
| `CA05` | `F09` | RF2, RF8 | El cajero confirma el pago del pedido desde la caja y ve la boleta con IVA. Después, el cliente lee el pedido en `pagado`, y la boleta cumple neto + IVA = total. MongoDB tiene el cobro confirmado y la boleta. |
| `CA06` | `F04` | RF1 | Si la respuesta de creación se pierde después de que el servidor la procesó y el cliente reintenta, el reintento usa la misma `Idempotency-Key` y recibe el mismo pedido (`200`). Existe un solo pedido con esa llave. |
| `CA07` | `F09` | RF4 | Un cliente no ve pedidos en la caja, y su intento de confirmar un pago recibe `403 FORBIDDEN`. El pedido sigue en `pendiente_pago`. |
| `CA08` | `F04` | RF1 | Con `payments` detenido, confirmar el pedido muestra un mensaje comprensible y no queda ningún pedido nuevo en la cuenta. Al volver el servicio, el mismo flujo crea el pedido. |
| `CA09` | `F05` | RF1, RF8 | Mis pedidos lista el pedido pagado. Su detalle muestra el estado "Pago confirmado" (la etiqueta de `pagado` en la interfaz), el total y la dirección que entrega `resumenPedido`, que combina `orders`, `inventory` y `payments`; el cobro está `CONFIRMADO`. Tras recargar, el pedido sigue listado. |
| `CA10` | `F05`, `F02` | RF12 | Sin sesión, y con una cookie de sesión inválida, Mis pedidos redirige al ingreso. Otro cliente recibe `FORBIDDEN` por GraphQL y `403` por REST al pedir el pedido ajeno, sin datos. |
| `CA11` | `F05` | Módulo 8 | Una consulta `misPedidos` de 20 elementos con todos los campos se rechaza con `QUERY_TOO_COSTLY` y sin datos. |
| `CA12` | `F05` | Módulo 8 | Con `payments` detenido, el detalle del pedido indica que el estado del cobro no está disponible y no lo presenta como "Pendiente". |
| `CA13` | `F06` | RF3 | El cliente anula un pedido pendiente desde Mis pedidos indicando un motivo: la pantalla lo muestra "Anulado", una sesión nueva lo lee `anulado` y MongoDB conserva el pedido con su motivo y el cobro anulado. Un pedido entregado no ofrece "Anular" y su anulación por API responde `409`. |
| `CA14` | `F03`, `F08` | RF5, RF6, RF11 | Un visitante se registra en `registro.html` después de validar su correo y queda con sesión; un RUN con dígito verificador incorrecto se rechaza en pantalla sin crear la cuenta; el administrador registra un cliente en `admin-clientes.html` y el cliente recibe en Mailpit su clave temporal. |
| `CA15` | `F12` | RF9 | El dueño consulta el reporte del día actual según la hora de Chile (`America/Santiago`, la del negocio) y este incluye los pedidos pagados antes en la misma ejecución (al menos uno). La pantalla muestra los mismos ingresos y pedidos efectivos que la respuesta de `/reports/sales`, que no contiene RUN, direcciones, correos ni teléfonos. Un cajero no obtiene el reporte (`403`). |
| `CA16` | `F07` | RF7, RF10 | El administrador cambia el precio de un producto en el mantenedor y el catálogo público, abierto en otra sesión, muestra el precio nuevo. Un precio `0` se rechaza en el servidor y el precio original se restaura al terminar. |
| `CA17` | `F11` | RF2, RF13 | Despacho ve el pedido pagado con su dirección y lo avanza a preparación, despacho y entrega; el cliente lo ve "Entregado" y MongoDB guarda el historial completo. Saltar de `pagado` a `entregado` responde `409`. |
| `CA18` | `F08` | RF10, RF12 | El administrador crea una cuenta de cajero; la clave temporal llega a Mailpit; con ella el cajero debe cambiar su contraseña antes de entrar a la caja, y después ingresa con la nueva. MongoDB guarda la cuenta sin cambio de clave pendiente. |

## Escenarios por Recorrido Crítico

| Recorrido | Éxito | Rechazo o fallo | Límite o recuperación | Por qué representan el riesgo del caso |
|---|---|---|---|---|
| `RC1` Catálogo | `P01` | `P02` (producto no disponible, precio según sesión) | `P03` (inventory detenido y recuperación) | Es la entrada de todas las ventas; mostrar precios equivocados o un catálogo vacío como válido engaña al cliente. |
| `RC2` Pedido y pago | `P04`, `P05` | `P07` (rol sin permiso intenta pagar) | `P06` (reintento sin duplicado), `P08` (payments detenido y recuperación) | Mueve dinero: duplicados, pagos marcados por quien no corresponde o pedidos a medias dañan al cliente y al negocio. |
| `RC3` Mis pedidos | `P09` | `P10` (sin sesión, sesión expirada, recurso ajeno) | `P11` (límite de costo GraphQL), `P12` (payments detenido) | Expone datos personales y de pago; la agregación no debe filtrar datos ajenos ni presentar información incompleta como completa. |

Los flujos que no son recorridos críticos tienen una prueba de extremo a extremo cada uno, con su caso exitoso y su rechazo (`P13`–`P18`), para que ningún requisito en alcance quede sin criterio propio.

## Fichas de Prueba

Todas las fichas comparten las reglas comunes: precondición de versión y estado inicial, evidencias y restauración. Cada una indica lo propio.

### P01 — Catálogo para visitante
| Campo | Contenido |
|---|---|
| Identificación | `P01`, flujo `F01`, RF1 y RF7, `CA01`. |
| Precondiciones | Sin sesión; todos los servicios `healthy`; catálogo semilla. |
| Procedimiento | Abrir `index.html` y esperar las tarjetas. Leer la respuesta de `GET /api/v1/products` y el texto de la grilla. |
| Resultado esperado | 8 productos en la respuesta y en pantalla; "Empanada de queso" se muestra a su `finalPrice` ($1.870). Respuesta `200` con `X-Correlation-Id`. |
| Verificación | Captura, `P01-a-red.json`, trazas con `route_forwarded` S10 y `db_read` en `inventory` (o caché vigente). |
| Restauración | No modifica datos. |

### P02 — Reglas del catálogo
| Campo | Contenido |
|---|---|
| Identificación | `P02`, `F01`, RF5 y RF7, `CA02`. |
| Precondiciones | Napolitana con `available: false`; promoción de carne para registrados vigente. |
| Procedimiento | Como visitante, abrir `index.html` y revisar el botón de `p-0003`. Luego ingresar como cliente y abrir `index.html`. |
| Resultado esperado | Botón de la napolitana deshabilitado. Carne a $3.500 para el visitante y a $3.150 para el cliente, igual que en la respuesta de la API. |
| Verificación | Dos capturas, dos archivos de red y las trazas. |
| Restauración | No modifica datos. |

### P03 — Catálogo con inventory detenido y recuperación
| Campo | Contenido |
|---|---|
| Identificación | `P03`, `F01`, RF1, `CA03`. |
| Precondiciones | Fase `sin-inventory`: `docker compose stop inventory`. Fase `recuperado`: servicio levantado y `healthy`. |
| Procedimiento | En `sin-inventory`, abrir `index.html` sin sesión. En `recuperado`, volver a abrir `index.html`. |
| Resultado esperado | Primero, un mensaje con "no está disponible" y ninguna tarjeta ni texto de catálogo vacío; el gateway responde `502 BAD_GATEWAY`. Después, el catálogo con productos. |
| Verificación | Capturas de ambas fases, red y trazas (`route_forwarded` con estado de error). |
| Restauración | `docker compose up -d --wait inventory`. |

### P04 — Crear un pedido
| Campo | Contenido |
|---|---|
| Identificación | `P04`, `F04`, RF1 y RF4, `CA04`. |
| Precondiciones | Cliente `constanza@gmail.com` en comuna con reparto (Maipú); carrito vacío. |
| Procedimiento | Ingresar, agregar 2 "Empanada de pino" y 1 "Empanada de carne", ir al carrito, elegir depósito y confirmar. Abrir una sesión nueva y leer `GET /api/v1/orders/{id}`. |
| Resultado esperado | `201` con estado `pendiente_pago` y total $8.150 (precio de carne con promoción); el modal muestra el mismo número y total; la sesión nueva lee lo mismo. |
| Verificación | Capturas, red, trazas (`auth_validation`, `session_validation`, `route_forwarded` S15, `service_call_verified`, `identity_accepted`, `db_write` en `orders` y `payments`) y `P04-persistencia.json`. |
| Restauración | Restauración común. |

### P05 — Confirmar el pago y emitir la boleta
| Campo | Contenido |
|---|---|
| Identificación | `P05`, `F09`, RF2 y RF8, `CA05`. |
| Precondiciones | Pedido de `P04` en `pendiente_pago`; cuenta de cajero. |
| Procedimiento | Ingresar como cajero en `ventas.html`, buscar el pedido, confirmar con una referencia de depósito ficticia y ver la boleta. Con el cliente, leer el pedido y la boleta. |
| Resultado esperado | Boleta visible con IVA; el pedido queda `pagado`; neto + IVA = total. |
| Verificación | Capturas, red, trazas (S20) y persistencia del cobro y la boleta. |
| Restauración | Restauración común. |

### P06 — Reintento sin pedido duplicado
| Campo | Contenido |
|---|---|
| Identificación | `P06`, `F04`, RF1, `CA06`. |
| Precondiciones | Cliente con un producto en el carrito. |
| Procedimiento | Interceptar la primera respuesta de `POST /api/v1/orders`: dejar que el servidor la procese y cortar la conexión hacia el navegador. Ver el error en pantalla y volver a confirmar. |
| Resultado esperado | Error de conexión en pantalla; el reintento lleva la misma `Idempotency-Key`, responde `200` con el mismo pedido, y el cliente lo ve una sola vez. MongoDB cuenta un único pedido con esa llave. |
| Verificación | Capturas, red (con la llave), trazas y `pedidosConLaMismaLlave` en la persistencia. |
| Restauración | Restauración común. |

### P07 — Un cliente no puede confirmar pagos
| Campo | Contenido |
|---|---|
| Identificación | `P07`, `F09`, RF4, `CA07`. |
| Precondiciones | Cliente con sesión y un pedido propio recién creado en `pendiente_pago`. |
| Procedimiento | Abrir `ventas.html` y luego, desde la página, llamar a `POST /api/v1/payments/{id}/confirmation`. Leer el pedido. |
| Resultado esperado | La caja no muestra pedidos; la confirmación responde `403 FORBIDDEN`; el pedido sigue en `pendiente_pago`. |
| Verificación | Captura, red, trazas (`route_denied`) y persistencia del pedido. |
| Restauración | Restauración común. |

### P08 — Crear un pedido con payments detenido y recuperación
| Campo | Contenido |
|---|---|
| Identificación | `P08`, `F04`, RF1, `CA08`. |
| Precondiciones | Fase `sin-payments`: `docker compose stop payments`. Fase `recuperado`: servicio `healthy`. |
| Procedimiento | Con el servicio detenido, agregar un producto y confirmar, y comparar los pedidos del cliente antes y después. Con el servicio arriba, repetir la confirmación. |
| Resultado esperado | Mensaje comprensible y sin pedido nuevo; después, un pedido creado. |
| Verificación | Capturas de ambas fases, red, trazas y persistencia del pedido creado en la recuperación. |
| Restauración | `docker compose up -d --wait payments`. |

### P09 — Mis pedidos por GraphQL
| Campo | Contenido |
|---|---|
| Identificación | `P09`, `F05`, RF1 y RF8, `CA09`. |
| Precondiciones | Pedido de `P04` pagado en `P05`. |
| Procedimiento | Abrir `mis-pedidos.html`, abrir el detalle del pedido, comparar con la respuesta de `resumenPedido` y recargar la página. |
| Resultado esperado | Detalle "Pago confirmado", total igual al de la respuesta, cobro `CONFIRMADO`, dirección visible; el pedido sigue listado tras recargar. |
| Verificación | Capturas, red (`/graphql`) y trazas con las llamadas de `graphql` a `orders`, `inventory` y `payments` bajo el mismo `correlationId`. |
| Restauración | No modifica datos. |

### P10 — Mis pedidos sin sesión, con sesión expirada y con un pedido ajeno
| Campo | Contenido |
|---|---|
| Identificación | `P10`, `F05` y `F02`, RF12, `CA10`. |
| Precondiciones | Pedido de `P04`; un segundo cliente registrado durante la prueba por la API real. |
| Procedimiento | (a) Abrir Mis pedidos sin sesión. (b) Con sesión, reemplazar la cookie `__Host-sid` por un valor inválido y abrir Mis pedidos. (c) Con el segundo cliente, pedir el pedido por GraphQL y por REST. |
| Resultado esperado | (a) y (b) redirigen a `login.html`; (c) `FORBIDDEN` con `resumenPedido: null` y `403`, sin datos del pedido. |
| Verificación | Capturas, red y trazas (`session_validation` inactiva, `identity_accepted` con el id del segundo cliente y la respuesta denegada). |
| Restauración | Restauración común. |

### P11 — Límite de costo de GraphQL
| Campo | Contenido |
|---|---|
| Identificación | `P11`, `F05`, Módulo 8, `CA11`. |
| Precondiciones | Cliente con sesión. |
| Procedimiento | Desde `mis-pedidos.html`, enviar `misPedidos(primeros: 20)` con todos los campos. |
| Resultado esperado | Respuesta `400` con `errors[0].extensions.code = QUERY_TOO_COSTLY` y `data` nulo. |
| Verificación | Red y trazas. |
| Restauración | No modifica datos. |

### P12 — Detalle del pedido con payments detenido
| Campo | Contenido |
|---|---|
| Identificación | `P12`, `F05`, Módulo 8, `CA12`. |
| Precondiciones | Fase `sin-payments`; pedido de `P04`. |
| Procedimiento | Abrir el detalle del pedido en Mis pedidos. |
| Resultado esperado | El detalle avisa "no disponible" para el cobro y no muestra "Estado cobro: Pendiente". |
| Verificación | Captura, red (la respuesta de GraphQL con `pago: null` y su error) y trazas. |
| Restauración | `docker compose up -d --wait payments`. |

### P13 — Anular un pedido con motivo
| Campo | Contenido |
|---|---|
| Identificación | `P13`, `F06`, RF3, `CA13`. |
| Precondiciones | Cliente con sesión; pedido semilla `ORD-2026-0819` entregado. |
| Procedimiento | Crear un pedido por depósito, abrir Mis pedidos, pulsar "Anular", elegir el motivo "Error en el pedido" y confirmar. Leer el pedido desde una sesión nueva. Revisar que `ORD-2026-0819` no ofrece "Anular" e intentar anularlo por API. |
| Resultado esperado | El pedido aparece "Anulado"; la sesión nueva lo lee `anulado`; el pedido entregado no tiene botón y la API responde `409`. |
| Verificación | Capturas, red, trazas (S18 y la anulación del cobro en `payments`) y persistencia (`cancelReason` y cobro `anulado`). |
| Restauración | Restauración común. |

### P14 — Registro de clientes, propio y asistido
| Campo | Contenido |
|---|---|
| Identificación | `P14`, `F03` y `F08`, RF5, RF6 y RF11, `CA14`. |
| Precondiciones | Sin sesión para el registro propio; cuenta de administrador para el asistido; Mailpit disponible. |
| Procedimiento | (a) En `registro.html`, completar la ficha con un RUN válido, validar el correo y crear la cuenta. (b) Repetir con un RUN de dígito verificador incorrecto. (c) Como administrador, registrar otro cliente en `admin-clientes.html` y buscar su correo en Mailpit. |
| Resultado esperado | (a) El correo se marca verificado y la cuenta queda creada con sesión. (b) Mensaje de RUN no válido y ninguna cuenta con ese correo. (c) El cliente aparece en el listado y su correo con la clave temporal llega a Mailpit. |
| Verificación | Capturas, red, trazas (S05, S04, `mailcheck-sim`, `auth`) y persistencia (`clients.clients` sin RUN ni dirección en la proyección). |
| Restauración | Restauración común. |

### P15 — Reporte de ventas
| Campo | Contenido |
|---|---|
| Identificación | `P15`, `F12`, RF9, `CA15`. |
| Precondiciones | Pedidos pagados de la misma ejecución; cuentas de dueño y cajero. |
| Procedimiento | Como dueño, abrir `reportes.html`, elegir como período el día actual en Chile y consultar. Como cajero, pedir el mismo reporte por API. |
| Resultado esperado | Al menos un pedido efectivo (el pagado en `P05`); ingresos y pedidos efectivos iguales a la respuesta; la respuesta no contiene `run`, `address`, `deliveryAddress`, `email` ni `phone`; el cajero recibe `403`. |
| Verificación | Captura, red y trazas (S24, `db_read` agregado en `orders`). |
| Restauración | No modifica datos. |

### P16 — Mantenedor de productos
| Campo | Contenido |
|---|---|
| Identificación | `P16`, `F07`, RF7 y RF10, `CA16`. |
| Precondiciones | Producto `p-0008` (Bebida 350ml) a $1.200; cuenta de administrador. |
| Procedimiento | Editar el precio a $1.350 en `admin-productos.html`. En otra sesión sin cuenta, abrir el catálogo. Enviar por API un precio `0`. Restaurar $1.200. |
| Resultado esperado | El catálogo muestra $1.350; el precio `0` responde `400`; al final el producto vuelve a $1.200. |
| Verificación | Capturas, red, trazas (S30 y `db_write` en `inventory.products`) y persistencia del producto. |
| Restauración | La prueba deja el precio en $1.200. |

### P17 — Despacho de un pedido
| Campo | Contenido |
|---|---|
| Identificación | `P17`, `F11`, RF2 y RF13, `CA17`. |
| Precondiciones | Cuentas de cliente, cajero y despacho. |
| Procedimiento | El cliente crea un pedido y el cajero confirma su pago. Despacho intenta por API pasarlo directo a `entregado` y luego, en `despacho.html`, lo avanza a preparación, despacho y entrega. El cliente abre Mis pedidos. |
| Resultado esperado | El salto responde `409`; la cola muestra la dirección; tras la entrega el pedido sale de la cola y el cliente lo ve "Entregado". |
| Verificación | Capturas, red, trazas (S23) y persistencia del historial. |
| Restauración | Restauración común. |

### P18 — Alta de personal con clave temporal
| Campo | Contenido |
|---|---|
| Identificación | `P18`, `F08`, RF10 y RF12, `CA18`. |
| Precondiciones | Cuenta de administrador; Mailpit disponible. |
| Procedimiento | Crear un cajero en `admin-usuarios.html`, leer la clave temporal en Mailpit, ingresar con ella, cambiar la contraseña en el aviso obligatorio y volver a ingresar con la nueva. |
| Resultado esperado | El correo llega con una clave `Tmp-…`; el ingreso con ella exige el cambio antes de mostrar la caja; con la clave nueva se entra a `ventas.html`. |
| Verificación | Capturas, red, trazas (S08, S29) y persistencia (`auth.accounts` con rol `cajero` y sin cambio pendiente). |
| Restauración | Restauración común. |

## Pruebas de Regresión

Se ejecutan después de cada incremento y en la versión final, antes de dar por cerrado un cambio.

| Prueba | Qué cubre | Cómo se ejecuta |
|---|---|---|
| `RG1` | 15 recorridos de interfaz de todos los roles (`F01`, `F02`, `F04`, `F05`, `F07`, `F08`, `F09`, `F11`, `F12`, `F13`) en escritorio y un recorrido móvil | `docker compose --profile tests run --rm ui-tests` |
| `RG2` | `smoke_auth` 35, `smoke_gateway` 41, `e2e` 119 (incluye `F03`, `F06` y `F10` por API), `contracts` 34 y `resilience` 29 | `powershell -File infra/scripts/run-evidence.ps1` |
| `RG3` | Pruebas unitarias de `api.js` y del GraphQL Gateway | `node --test tests/frontend-api.test.js` y `cd services/graphql && npm test` |

## Control de Cambios del Protocolo

| Versión | Fecha | Cambio | Motivo | Pruebas a repetir |
|---|---|---|---|---|
| 0.9 | 2026-11-21 | Ensayo de la herramienta en escritorio (resultados descartados, no son ejecuciones) | Comprobar el script antes de ejecutar: en `P09` la etiqueta de `pagado` en la interfaz es "Pago confirmado", y en `P11` el rechazo llega con HTTP `400` | Ninguna; el ensayo no se cuenta |
| 1.0 | 2026-11-21 | Versión inicial | — | — |
| 1.1 | 2026-11-21 | La herramienta calcula la versión sin considerar los registros de `validacion/` y `evidencias/` | `RUN03` quedó marcada `dirty` por los CSV que escribió `RUN02`, sin cambios de código | Ninguna: no cambia criterios ni procedimientos |
| 1.2 | 2026-11-21 | Se agregan `CA13`–`CA18` y las fichas `P13`–`P18` | `RUN02` y `RUN03` dejaron seis requisitos (`RF3`, `RF6`, `RF9`, `RF10`, `RF11`, `RF13`) solo con regresión, sin criterio propio. Los criterios nuevos se escriben y versionan antes de ejecutarlos | `P01`–`P18` en ejecuciones nuevas desde el estado inicial. En el ensayo, `P15` comparaba $0 con $0 porque el reporte de "hoy" no traía pedidos; antes de ejecutar, `CA15` se precisa para exigir los pedidos pagados del día de Chile |
