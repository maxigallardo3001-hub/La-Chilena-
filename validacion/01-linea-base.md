# Etapa 1 — Línea Base y Alcance

## Identificación

| Campo | Valor |
|---|---|
| Caso | Caso 19, Sistema de Ventas On-line y Delivery, adaptado a la empanadería *La Chilena* (Maipú). |
| Integrante | Maximiliano Gallardo (trabajo individual). |
| Versión inicial | Etiqueta `v3.0-base` = commit `3c69ea7` del repositorio `La-Chilena-`: frontend v2.1 integrado con el backend de la Unidad 2. El backend entregado por separado en la Unidad 2 es el commit `f5ba1d9` del repositorio `La-Chilena-Backend`. |
| Versión final evaluada | Se declara en `03-resultados.md` con su etiqueta y commit. |
| Zona horaria de los registros | `America/Santiago` (UTC−03:00 en noviembre). |

## Ficha del Entorno

| Componente | Versión | Rol |
|---|---|---|
| Sistema operativo del equipo | Windows 11 Home 10.0.26200, WSL 3.0.5 (kernel 6.18) | Anfitrión |
| Docker Engine / Compose | 29.9.2 / 5.6.1 (Docker Desktop) | Despliegue de los 15 contenedores |
| Frontend | nginx 1.27.3-alpine sirviendo `frontend/` en `https://localhost:8080` | Pantallas responsivas (12) |
| API Gateway y servicios Python | Python 3.12.16, FastAPI 0.162, Starlette 1.10, Uvicorn 0.54, PyMongo 4.19, Motor 3.7 | `gateway`, `auth`, `clients`, `inventory`, `orders`, `payments`, `notifications`, simuladores |
| GraphQL Gateway | Node.js 22.23.5, Express 4.22.3, Apollo Server 3.13.0, DataLoader 2.2.2 | Agregación privada |
| Persistencia | MongoDB 7.0.45, un usuario por base | Datos de cada subsistema |
| Administrador de secretos | HashiCorp Vault 1.17.6 en modo desarrollo, KV v2 por HTTPS | Credenciales de servicio y de base de datos |
| Correo | Mailpit (SMTP local) | Claves temporales y boletas |
| Pruebas de navegador | Playwright 1.49.1 con Chromium, en el contenedor `ui-tests` | Recorridos críticos (`tests/recorridos.py`) y regresión de interfaz (`tests/ui.py`) |
| Dependencias de código | `requirements.txt` y `services/graphql/package-lock.json` con versiones fijas | Reproducibilidad |

**Configuración sin secretos.** `python infra/scripts/make_env.py` genera el `.env` con valores aleatorios (no se versiona; `.gitignore` lo excluye). `vault-init` carga los valores en Vault y cada servicio lee solo su ruta con un token de solo lectura.

**Datos ficticios y cuentas por rol.** Con `SEED_DEMO_DATA=true` se cargan 8 productos, 2 promociones, 2 pedidos de muestra y estas cuentas, cuyas contraseñas están en las variables `DEMO_PASSWORD_*` del `.env`:

| Rol | Cuenta |
|---|---|
| Cliente | `constanza@gmail.com` |
| Administrador | `admin@lachilena.cl` |
| Cajero | `cajero@lachilena.cl` |
| Despacho | `despacho@lachilena.cl` |
| Dueño | `dueno@lachilena.cl` |

**Inicio, detención y restauración del estado inicial.**

```bash
python infra/scripts/make_env.py        # solo la primera vez
docker compose up -d --build --wait     # inicia los 15 contenedores
docker compose down                     # detiene conservando los datos
docker compose down -v                  # borra datos y certificados: vuelve al estado inicial en el siguiente up
```

Las ejecuciones de validación parten siempre de `docker compose down -v` (lo hace `infra/scripts/run_validacion.py --fresh`), con lo que MongoDB, Vault y los certificados se regeneran y los datos ficticios se vuelven a sembrar.

## Estado Inicial de la Integración (RUN00)

| Ejecución | Qué se hizo | Resultado | Evidencia |
|---|---|---|---|
| `RUN00a` | Clon nuevo de `v3.0-base` en Windows y `docker compose up` | **Fallido**: el contenedor `certs` termina con código 2 (`set: illegal option -`) porque Git convierte los `.sh` a CRLF. Origina `INC-01`. | `linea-base/RUN00a/RUN00a-clon-windows.log` |
| `RUN00b` | `v3.0-base` exportada con LF, `run-evidence.ps1` completo en el proyecto aislado `lachilena-base` | 13/13 servicios `healthy`; `smoke_auth` 35/35, `smoke_gateway` 41/41, `e2e` 119/119, `contracts` 34/34, `ui` 15/15 | `linea-base/RUN00b/*.log` |

**Lo integrado al inicio.** Todas las pantallas consumían la API real a través del gateway: catálogo, ingreso y sesión, registro, carrito y pedido, Mis pedidos por GraphQL, mantenedores, caja, despacho y reportes. La pantalla de ayuda es estática.

**Lo incompleto o con problemas conocidos al inicio.**

| ID | Problema | Efecto | Tratamiento |
|---|---|---|---|
| L1 | Los `.sh` quedan con CRLF al clonar en Windows | Otra persona no puede iniciar el sistema desde el repositorio | `INC-01`, corregido en `INC1` |
| L2 | El gateway servía también las pantallas: no había un contenedor frontend propio | No se distingue el componente frontend del API Gateway | Cambio de arquitectura `INC2` |
| L3 | Los logs solo registraban cada solicitud (`request`), sin la validación con `auth`, la verificación de credenciales ni el acceso a datos | No se puede reconstruir el recorrido interno de una acción | `INC3` |
| L4 | Revisión del código de `mis-pedidos.html` (16-nov): si `payments` no responde, el detalle muestra el cobro como "Pendiente" | Un fallo de una dependencia se presenta como dato válido | Se mide con `P12` antes de corregir |
| L5 | Solo `mis-pedidos.html` muestra un estado de carga explícito | El usuario no distingue "cargando" de "vacío" en el resto | Se observa en las capturas; se registra si afecta un criterio |
| L6 | Servipag y el validador de correos son dobles de prueba; Vault en modo desarrollo | Limita las conclusiones (ver amenazas a la validez) | Declarado |

## Clasificación de Dependencias

| Dependencia | Tipo | Comentario |
|---|---|---|
| `frontend`, `gateway`, `auth`, `clients`, `inventory`, `orders`, `payments`, `notifications`, `graphql` | Real (propio) | Se ejecutan realmente en contenedores. |
| MongoDB 7 | Real | Persistencia de todas las pruebas. |
| HashiCorp Vault | Real, modo desarrollo | Almacenamiento en memoria; se regenera en cada `up`. |
| Servipag (`servipag-sim`) | Doble de prueba | Preserva el contrato, la firma HMAC del aviso y las transiciones. Las conclusiones de pago se limitan a ese contrato simulado, como aclaró el docente; no demuestran interoperabilidad con Servipag real. |
| Validador de correos (`mailcheck-sim`) | Doble de prueba | Contrato con API key; acepta correos con formato válido. |
| Servidor de correo | Doble (Mailpit) | Recibe los correos sin enviarlos a Internet. |

**Analítica y gRPC.** Se mantiene la decisión `ADR-001` de la Unidad 2 (README, Módulo 9): el volumen del caso (unos 100 pedidos diarios) no justifica un subsistema de analítica ni gRPC, y el reporte de ventas se resuelve con agregaciones indexadas en MongoDB. No se agregan pruebas de esos componentes; la ausencia se remite a esa decisión.

## Diagrama del Recorrido de las Solicitudes (versión actualizada)

```mermaid
sequenceDiagram
    autonumber
    participant B as Navegador
    participant F as frontend (nginx :8080)
    participant G as API Gateway (:8443)
    participant A as auth
    participant V as Vault
    participant O as orders
    participant I as inventory
    participant C as clients
    participant P as payments
    participant M as MongoDB
    G->>V: secrets_loaded (credenciales del gateway, al iniciar y cada 5 min)
    O->>V: secrets_loaded (accept_api-gateway y credenciales salientes)
    B->>F: GET /carrito.html
    F-->>B: HTML + assets/js/config.js (URL del gateway)
    B->>G: POST /api/v1/orders (cookie __Host-sid, X-CSRF-Token, Idempotency-Key, Origin :8080)
    G->>G: CORS, límite de solicitudes, Origin, ruta S15
    G->>A: POST /introspect con su credencial de servicio
    A->>M: db_read sessions, accounts / db_write sessions
    A-->>G: active, user_id, roles, csrfValid (session_validation)
    G->>O: POST /orders + X-Service-Credential + identidad verificada (route_forwarded)
    O->>O: Guard: service_call_verified (Vault) e identity_accepted (rol cliente)
    O->>C: GET /internal/clients/{id}/delivery-info
    O->>I: POST /internal/products/availability-check (precios del servidor)
    O->>M: db_write counters, orders (insert)
    O->>P: POST /internal/payments
    P->>M: db_write payments (insert)
    O-->>G: 201 {id, total, status}
    G-->>B: 201 + X-Correlation-Id (el mismo en todos los logs)
```

Cada solicitud del navegador recibe un `X-Correlation-Id` en el gateway, que viaja a cada servicio y aparece en todas sus líneas de log. Es el vínculo entre la captura, la solicitud y la respuesta, las trazas de backend y la comprobación de persistencia de una misma ejecución.

## Recorridos Críticos Seleccionados

| Recorrido | Flujos | Cubre | Subsistemas |
|---|---|---|---|
| `RC1` Consultar el catálogo | `F01` | Lectura | `inventory` |
| `RC2` Crear un pedido y confirmar su pago | `F04`, `F09` | Cambio persistente de estado, regla de idempotencia, permisos por rol | `orders`, `inventory`, `clients`, `payments` |
| `RC3` Consultar Mis pedidos por GraphQL | `F05` | Acceso protegido, recurso ajeno, agregación de dos o más subsistemas | `graphql`, `orders`, `inventory`, `payments` |

Los demás flujos del inventario siguen en el alcance; se validan con la regresión de interfaz (`tests/ui.py`) y de API (`tests/e2e.py`), y sus conclusiones se limitan a esa evidencia.
