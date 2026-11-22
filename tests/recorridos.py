import json
import os
import random
import re
import sys
import time
import urllib.request
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright

from browser_net import BROWSER_ARGS, start_forwarding

FRONT = "https://localhost:8080"
API = "https://localhost:8443/api/v1"
ZONE = ZoneInfo("America/Santiago")
VIEWPORTS = {
    "escritorio": {"viewport": {"width": 1366, "height": 860}},
    "movil": {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True, "device_scale_factor": 2},
}
CLIENT = ("constanza@gmail.com", os.environ["DEMO_PASSWORD_CLIENTE"])
CASHIER = ("cajero@lachilena.cl", os.environ["DEMO_PASSWORD_CAJERO"])
ADMIN = ("admin@lachilena.cl", os.environ["DEMO_PASSWORD_ADMIN"])
OWNER = ("dueno@lachilena.cl", os.environ["DEMO_PASSWORD_DUENO"])
DISPATCHER = ("despacho@lachilena.cl", os.environ["DEMO_PASSWORD_DESPACHO"])
HIDDEN_KEYS = re.compile(r"csrf|token|password|cookie", re.IGNORECASE)
RESUMEN = ("query Resumen($id: ID!) { resumenPedido(orderId: $id) { pedido { id estado total } pago { estado } "
           "direccionEntrega } }")
COSTLY = ("query MisPedidos($n: Int) { misPedidos(primeros: $n) { edges { node { id estado total puedeAnular "
          "items { nombre cantidad precioUnitario producto { descripcion disponible } } } } pageInfo { hasNextPage } } }")
expect.set_options(timeout=15000)


def now():
    return datetime.now(ZONE).isoformat(timespec="seconds")


def clean(value):
    if isinstance(value, dict):
        return {k: ("[oculto]" if HIDDEN_KEYS.search(k) else clean(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


class Evidence:
    def __init__(self, run, viewport, out):
        self.run, self.viewport, self.out = run, viewport, out
        os.makedirs(out, exist_ok=True)

    def path(self, test_id, name):
        return os.path.join(self.out, f"{test_id}-{name}")

    def state(self):
        file = os.path.join(self.out, "estado.json")
        return json.load(open(file, encoding="utf8")) if os.path.exists(file) else {}

    def save_state(self, data):
        json.dump(data, open(os.path.join(self.out, "estado.json"), "w", encoding="utf8"), ensure_ascii=False, indent=2)


class Session:
    def __init__(self, browser, evidence, test_id, step, credentials=None):
        self.evidence, self.test_id, self.step = evidence, test_id, step
        options = {"ignore_https_errors": True, "locale": "es-CL", **VIEWPORTS[evidence.viewport]}
        self.context = browser.new_context(**options)
        self.page = self.context.new_page()
        self.responses = []
        self.errors = []
        self.page.on("response", lambda r: self.responses.append(r) if r.url.startswith(API) and r.request.method != "OPTIONS" else None)
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        if credentials:
            self.login(*credentials)

    def login(self, email, password):
        self.page.goto(FRONT + "/login.html")
        self.page.fill("#email", email)
        self.page.fill("#pass", password)
        self.page.press("#pass", "Enter")
        self.page.wait_for_url(lambda url: "login.html" not in url)
        self.page.wait_for_load_state("networkidle")

    def open(self, path):
        self.page.goto(FRONT + "/" + path)
        self.page.wait_for_load_state("networkidle")

    def call(self, script):
        return self.page.evaluate(script)

    def shot(self, name):
        path = self.evidence.path(self.test_id, f"{self.step}-{name}.png")
        self.page.wait_for_timeout(300)
        self.page.screenshot(path=path, full_page=False)
        return os.path.basename(path)

    def network(self):
        calls = []
        for response in self.responses:
            request = response.request
            try:
                body = response.json()
            except Exception:
                body = None
            try:
                sent = request.post_data_json
            except Exception:
                sent = None
            calls.append({
                "metodo": request.method, "url": response.url, "estado": response.status,
                "correlationId": response.headers.get("x-correlation-id"),
                "idempotencyKey": request.headers.get("idempotency-key"),
                "cuerpoEnviado": clean(sent), "respuesta": clean(body),
            })
        path = self.evidence.path(self.test_id, f"{self.step}-red.json")
        json.dump(calls, open(path, "w", encoding="utf8"), ensure_ascii=False, indent=2)
        return os.path.basename(path), [c["correlationId"] for c in calls if c["correlationId"]]

    def close(self):
        self.context.close()


TESTS = {}


def test(test_id, flow, criterion, expected, phase):
    def register(function):
        TESTS.setdefault(phase, []).append((test_id, flow, criterion, expected, function))
        return function
    return register


def by_status(session, path):
    return session.call(f"API.get('{path}').then(r => ({{ok: true, data: r}})).catch(e => ({{ok: false, status: e.status, code: e.code}}))")


@test("P01", "F01", "CA01", "El catálogo muestra los productos que entrega inventory, con el precio final calculado por el servidor.", "normal")
def catalog_visitor(browser, ev, sink):
    s = Session(browser, ev, "P01", "a")
    s.open("index.html")
    expect(s.page.locator("[data-add]").first).to_be_visible()
    sink["capturas"].append(s.shot("catalogo"))
    api = next(r for r in s.responses if r.url.startswith(API + "/products")).json()["items"]
    cards = s.page.locator("#productGrid").inner_text()
    queso = next(p for p in api if p["name"] == "Empanada de queso")
    shown = f"{queso['finalPrice']:,}".replace(",", ".")
    assert len(api) == 8, f"inventory devolvió {len(api)} productos"
    assert all(p["name"] in cards for p in api), "falta un producto de la respuesta en la pantalla"
    assert shown in cards, f"la pantalla no muestra el precio final {shown}"
    net, ids = s.network()
    sink["red"].append(net)
    sink["correlationIds"] += ids
    sink["observado"] = f"{len(api)} productos en pantalla y en la respuesta; queso a ${shown} en ambos."
    s.close()


@test("P02", "F01", "CA02", "Un producto no disponible no se puede agregar y la promoción para registrados solo aplica con sesión de cliente.", "normal")
def catalog_rules(browser, ev, sink):
    visitor = Session(browser, ev, "P02", "a")
    visitor.open("index.html")
    expect(visitor.page.locator('[data-add="p-0003"]')).to_be_disabled()
    visitor_items = next(r for r in visitor.responses if r.url.startswith(API + "/products")).json()["items"]
    sink["capturas"].append(visitor.shot("visitante"))
    net, ids = visitor.network()
    sink["red"].append(net)
    client = Session(browser, ev, "P02", "b", CLIENT)
    client.open("index.html")
    expect(client.page.locator("[data-add]").first).to_be_visible()
    client_items = next(r for r in reversed(client.responses) if r.url.startswith(API + "/products")).json()["items"]
    sink["capturas"].append(client.shot("cliente"))
    net2, ids2 = client.network()
    sink["red"].append(net2)
    sink["correlationIds"] += ids + ids2
    carne_v = next(p for p in visitor_items if p["id"] == "p-0004")["finalPrice"]
    carne_c = next(p for p in client_items if p["id"] == "p-0004")["finalPrice"]
    assert carne_v == 3500 and carne_c == 3150, (carne_v, carne_c)
    assert "3.150" in client.page.locator("#productGrid").inner_text()
    sink["observado"] = f"Napolitana con botón deshabilitado; carne a ${carne_v} para visitante y ${carne_c} para cliente."
    visitor.close()
    client.close()


@test("P03", "F01", "CA03", "Con inventory detenido la pantalla muestra un mensaje de servicio no disponible y no un catálogo vacío; al volver el servicio, el catálogo se recupera.", "sin-inventory")
def catalog_down(browser, ev, sink):
    s = Session(browser, ev, "P03", "a")
    s.open("index.html")
    grid = s.page.locator("#productGrid")
    expect(grid).to_contain_text("no está disponible")
    sink["capturas"].append(s.shot("inventory-detenido"))
    net, ids = s.network()
    sink["red"].append(net)
    sink["correlationIds"] += ids
    assert s.page.locator("[data-add]").count() == 0
    assert "No hay productos" not in grid.inner_text()
    state = ev.state()
    state["P03"] = {"mensaje": grid.inner_text().strip()}
    ev.save_state(state)
    sink["observado"] = "Mensaje: " + grid.inner_text().strip()
    sink["pendiente"] = "recuperado"
    s.close()


@test("P03", "F01", "CA03", "", "recuperado")
def catalog_recovered(browser, ev, sink):
    s = Session(browser, ev, "P03", "b")
    s.open("index.html")
    expect(s.page.locator("[data-add]").first).to_be_visible()
    sink["capturas"].append(s.shot("recuperado"))
    net, ids = s.network()
    sink["red"].append(net)
    sink["correlationIds"] += ids
    sink["observado"] = "Tras levantar inventory, el catálogo vuelve a mostrar los productos."
    s.close()


def add_to_cart(s, items):
    s.open("index.html")
    for product, quantity in items:
        for _ in range(quantity):
            s.page.click(f'[data-add="{product}"]')
    s.open("carrito.html")
    s.page.click('[data-pay="deposito"]')


@test("P04", "F04", "CA04", "El cliente confirma un pedido desde el carrito; la pantalla muestra el número y el total que calcula el servidor, y el pedido se lee igual desde una sesión nueva.", "normal")
def create_order(browser, ev, sink):
    s = Session(browser, ev, "P04", "a", CLIENT)
    add_to_cart(s, [("p-0001", 2), ("p-0004", 1)])
    sink["capturas"].append(s.shot("carrito"))
    s.page.click("#confirmBtn")
    expect(s.page.locator("#paymentInfoModal")).to_be_visible()
    title = s.page.locator("#createdOrderTitle").inner_text()
    sink["capturas"].append(s.shot("pedido-creado"))
    created = next(r for r in s.responses if r.url == API + "/orders" and r.request.method == "POST")
    body = created.json()
    order_id = body["id"]
    assert created.status == 201 and order_id in title and f"{body['total']:,}".replace(",", ".") in title, title
    assert body["total"] == 2 * 2500 + 3150 and body["status"] == "pendiente_pago", body
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    fresh = Session(browser, ev, "P04", "b", CLIENT)
    read = by_status(fresh, f"/orders/{order_id}")
    net2, ids2 = fresh.network()
    sink["red"].append(net2)
    fresh.close()
    assert read["ok"] and read["data"]["status"] == "pendiente_pago" and read["data"]["total"] == body["total"], read
    state = ev.state()
    state["pedido"] = order_id
    ev.save_state(state)
    sink["correlationIds"] += ids + ids2
    sink["pedido"] = order_id
    sink["observado"] = f"{title}; lectura desde una sesión nueva: {read['data']['status']} por ${read['data']['total']}."


@test("P05", "F09", "CA05", "El cajero confirma el pago del pedido; la pantalla muestra la boleta con IVA y el pedido queda pagado para el cliente.", "normal")
def confirm_payment(browser, ev, sink):
    order_id = ev.state()["pedido"]
    s = Session(browser, ev, "P05", "a", CASHIER)
    s.open("ventas.html")
    s.page.fill("#orderSearchInput", order_id)
    s.page.press("#orderSearchInput", "Enter")
    s.page.locator(f'[data-confirm="{order_id}"]').click()
    s.page.fill("#payReference", "DEP-" + uuid.uuid4().hex[:8].upper())
    sink["capturas"].append(s.shot("confirmar"))
    s.page.click("#submitPayBtn")
    expect(s.page.locator("#receiptModal")).to_be_visible()
    expect(s.page.locator("#receiptBody")).to_contain_text("IVA")
    sink["capturas"].append(s.shot("boleta"))
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    client = Session(browser, ev, "P05", "b", CLIENT)
    read = by_status(client, f"/orders/{order_id}")
    receipt = by_status(client, f"/orders/{order_id}/receipt")
    net2, ids2 = client.network()
    sink["red"].append(net2)
    client.close()
    assert read["ok"] and read["data"]["status"] == "pagado", read
    assert receipt["ok"] and receipt["data"]["total"] == receipt["data"]["net"] + receipt["data"]["iva"], receipt
    sink["correlationIds"] += ids + ids2
    sink["pedido"] = order_id
    sink["observado"] = f"Boleta {receipt['data']['receiptId']} por ${receipt['data']['total']}; el cliente ve el pedido {read['data']['status']}."


@test("P06", "F04", "CA06", "Si la respuesta de creación se pierde y el cliente reintenta, el servidor devuelve el mismo pedido y no crea otro.", "normal")
def retry_without_duplicate(browser, ev, sink):
    s = Session(browser, ev, "P06", "a", CLIENT)
    add_to_cart(s, [("p-0007", 1)])
    lost = {}

    def cut_first(route):
        if route.request.method == "POST" and not lost:
            response = route.fetch()
            lost["id"] = response.json().get("id")
            lost["key"] = route.request.headers.get("idempotency-key")
            route.abort("connectionreset")
        else:
            route.continue_()

    s.page.route(API + "/orders", cut_first)
    s.page.click("#confirmBtn")
    expect(s.page.locator("#cartError")).to_be_visible()
    sink["capturas"].append(s.shot("respuesta-perdida"))
    s.page.unroute(API + "/orders")
    s.page.click("#confirmBtn")
    expect(s.page.locator("#paymentInfoModal")).to_be_visible()
    title = s.page.locator("#createdOrderTitle").inner_text()
    sink["capturas"].append(s.shot("reintento"))
    retried = [r for r in s.responses if r.url == API + "/orders" and r.request.method == "POST"]
    net, ids = s.network()
    sink["red"].append(net)
    mine = by_status(s, "/orders/mine")
    s.close()
    same = [o for o in mine["data"]["items"] if o["id"] == lost["id"]]
    assert lost["id"] in title, (lost, title)
    assert retried and retried[-1].request.headers.get("idempotency-key") == lost["key"], "el reintento usó otra llave"
    assert retried[-1].status == 200 and len(same) == 1, (retried[-1].status, len(same))
    sink["correlationIds"] += ids
    sink["pedido"] = lost["id"]
    sink["idempotencyKey"] = lost["key"]
    sink["observado"] = (f"Primera respuesta cortada tras crear {lost['id']}; el reintento con la misma llave respondió "
                         f"{retried[-1].status} con el mismo pedido y Mis pedidos lo lista una vez.")


@test("P07", "F09", "CA07", "Un cliente no puede abrir la caja ni confirmar pagos; el pedido no cambia de estado.", "normal")
def client_cannot_pay(browser, ev, sink):
    order_id = None
    s = Session(browser, ev, "P07", "a", CLIENT)
    add_to_cart(s, [("p-0008", 1)])
    s.page.click("#confirmBtn")
    expect(s.page.locator("#paymentInfoModal")).to_be_visible()
    order_id = re.search(r"ORD-[\w-]+", s.page.locator("#createdOrderTitle").inner_text()).group(0)
    s.page.goto(FRONT + "/ventas.html")
    s.page.wait_for_load_state("networkidle")
    sink["capturas"].append(s.shot("ventas-con-cliente"))
    redirected = "ventas.html" not in s.page.url or s.page.locator("[data-confirm]").count() == 0
    attempt = s.call(f"API.post('/payments/{order_id}/confirmation', {{reference: 'FALSO-123'}})"
                     ".then(() => ({ok: true})).catch(e => ({ok: false, status: e.status, code: e.code}))")
    after = by_status(s, f"/orders/{order_id}")
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    assert redirected, "la pantalla de caja mostró pedidos a un cliente"
    assert attempt == {"ok": False, "status": 403, "code": "FORBIDDEN"}, attempt
    assert after["data"]["status"] == "pendiente_pago", after
    sink["correlationIds"] += ids
    sink["pedido"] = order_id
    sink["observado"] = f"Caja no accesible para el cliente; confirmación rechazada con {attempt['status']} {attempt['code']}; el pedido sigue {after['data']['status']}."


@test("P08", "F04", "CA08", "Con payments detenido, confirmar el pedido muestra un mensaje comprensible y no deja un pedido registrado; al volver el servicio, el pedido se crea.", "sin-payments")
def order_payments_down(browser, ev, sink):
    s = Session(browser, ev, "P08", "a", CLIENT)
    before = [o["id"] for o in by_status(s, "/orders/mine")["data"]["items"]]
    add_to_cart(s, [("p-0002", 1)])
    s.page.click("#confirmBtn")
    expect(s.page.locator("#cartError")).to_be_visible()
    message = s.page.locator("#cartError").inner_text().strip()
    sink["capturas"].append(s.shot("payments-detenido"))
    after = [o["id"] for o in by_status(s, "/orders/mine")["data"]["items"]]
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    assert after == before, "quedó un pedido registrado"
    assert "no está disponible" in message.lower() or "intenta" in message.lower(), message
    sink["correlationIds"] += ids
    sink["observado"] = f"Mensaje: {message}; Mis pedidos sin pedidos nuevos."
    sink["pendiente"] = "recuperado"


@test("P08", "F04", "CA08", "", "recuperado")
def order_payments_recovered(browser, ev, sink):
    s = Session(browser, ev, "P08", "b", CLIENT)
    add_to_cart(s, [("p-0002", 1)])
    s.page.click("#confirmBtn")
    expect(s.page.locator("#paymentInfoModal")).to_be_visible()
    order_id = re.search(r"ORD-[\w-]+", s.page.locator("#createdOrderTitle").inner_text()).group(0)
    sink["capturas"].append(s.shot("recuperado"))
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    sink["correlationIds"] += ids
    sink["pedido"] = order_id
    sink["observado"] = f"Tras levantar payments, el mismo flujo creó {order_id}."


@test("P09", "F05", "CA09", "Mis pedidos muestra el pedido pagado con el estado y total que entrega GraphQL, combinando orders, inventory y payments, y se mantiene al recargar.", "normal")
def my_orders(browser, ev, sink):
    order_id = ev.state()["pedido"]
    s = Session(browser, ev, "P09", "a", CLIENT)
    s.open("mis-pedidos.html")
    expect(s.page.locator("#ordersList")).to_contain_text(order_id)
    sink["capturas"].append(s.shot("listado"))
    s.page.locator(f"#ordersList :text('{order_id}')").first.scroll_into_view_if_needed()
    s.page.evaluate(f"openDetailModal('{order_id}')")
    expect(s.page.locator("#detailBody")).to_contain_text("Dirección de entrega")
    detail = s.page.locator("#detailBody").inner_text()
    sink["capturas"].append(s.shot("detalle"))
    summary = next(r for r in reversed(s.responses) if r.url == API + "/graphql").json()["data"]["resumenPedido"]
    s.page.reload()
    s.page.wait_for_load_state("networkidle")
    expect(s.page.locator("#ordersList")).to_contain_text(order_id)
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    assert summary["pedido"]["estado"] == "PAGADO" and summary["pago"]["estado"] == "CONFIRMADO", summary
    assert f"{summary['pedido']['total']:,}".replace(",", ".") in detail and "Pago confirmado" in detail, detail
    sink["correlationIds"] += ids
    sink["pedido"] = order_id
    sink["observado"] = f"Detalle: estado Pago confirmado, cobro {summary['pago']['estado']}, total ${summary['pedido']['total']}; el pedido sigue listado tras recargar."


@test("P10", "F05", "CA10", "Sin sesión o con sesión expirada se exige ingresar; otro cliente no obtiene datos de un pedido ajeno.", "normal")
def my_orders_denied(browser, ev, sink):
    order_id = ev.state()["pedido"]
    anon = Session(browser, ev, "P10", "a")
    anon.open("mis-pedidos.html")
    anon.page.wait_for_url(re.compile(r"login\.html"))
    sink["capturas"].append(anon.shot("sin-sesion"))
    anon.close()
    expired = Session(browser, ev, "P10", "b", CLIENT)
    expired.context.add_cookies([{"name": "__Host-sid", "value": "X" * 43, "url": "https://localhost:8443", "secure": True}])
    expired.open("mis-pedidos.html")
    expired.page.wait_for_url(re.compile(r"login\.html"))
    sink["capturas"].append(expired.shot("sesion-expirada"))
    net_b, ids_b = expired.network()
    expired.close()
    other = Session(browser, ev, "P10", "c")
    email = f"p10-{uuid.uuid4().hex[:8]}@example.cl"
    other.open("index.html")
    created = other.call(f"""(async () => {{
        const v = await API.post('/clients/email-verifications', {{email: '{email}'}});
        await API.post('/clients', {{run: '{make_run()}', name: 'Cliente Ajeno', address: 'Av. Pajaritos 100',
          comuna: 'Maipú', provincia: 'Santiago', region: 'Metropolitana', birthDate: '1990-01-01', sex: 'M',
          email: '{email}', phone: '+56987654321', password: 'Ajeno#2026ok', verificationId: v.verificationId}});
        return true; }})()""")
    other.login(email, "Ajeno#2026ok")
    foreign = other.call(f"API.graphql('Resumen', `{RESUMEN}`, {{id: '{order_id}'}})")
    direct = by_status(other, f"/orders/{order_id}")
    net_c, ids_c = other.network()
    other.close()
    sink["red"] += [net_b, net_c]
    sink["correlationIds"] += ids_b + ids_c
    assert created
    assert foreign["data"]["resumenPedido"] is None and foreign["errors"][0]["extensions"]["code"] == "FORBIDDEN", foreign
    assert direct == {"ok": False, "status": 403, "code": "FORBIDDEN"}, direct
    sink["pedido"] = order_id
    sink["observado"] = "Sin sesión y con cookie inválida redirige a login; el cliente ajeno recibe FORBIDDEN por GraphQL y 403 por REST, sin datos del pedido."


def make_run():
    digits = str(random.randint(10_000_000, 24_999_999))
    total = sum(int(d) * f for d, f in zip(reversed(digits), [2, 3, 4, 5, 6, 7] * 2))
    remainder = 11 - total % 11
    dv = "0" if remainder == 11 else "K" if remainder == 10 else str(remainder)
    return f"{digits[:-6]}.{digits[-6:-3]}.{digits[-3:]}-{dv}"


@test("P11", "F05", "CA11", "Una consulta GraphQL que supera el costo máximo configurado se rechaza antes de ejecutarse.", "normal")
def graphql_limit(browser, ev, sink):
    s = Session(browser, ev, "P11", "a", CLIENT)
    s.open("mis-pedidos.html")
    outcome = s.call(f"API.graphql('MisPedidos', `{COSTLY}`, {{n: 20}})"
                     ".then(r => ({ok: true})).catch(e => ({ok: false, status: e.status}))")
    rejected = [r for r in s.responses if r.url == API + "/graphql" and r.request.post_data_json.get("variables", {}).get("n") == 20]
    body = rejected[-1].json() if rejected else {}
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    assert not outcome["ok"] and rejected and rejected[-1].status == 400, (outcome, rejected and rejected[-1].status)
    assert body.get("data") is None and body["errors"][0]["extensions"]["code"] == "QUERY_TOO_COSTLY", body
    sink["correlationIds"] += ids
    sink["observado"] = f"La consulta de 20 pedidos con todos los campos respondió {rejected[-1].status} con QUERY_TOO_COSTLY y sin datos."


@test("P12", "F05", "CA12", "Con payments detenido, el detalle del pedido indica que el estado del cobro no está disponible y no lo presenta como un dato válido.", "sin-payments")
def my_orders_payments_down(browser, ev, sink):
    order_id = ev.state()["pedido"]
    s = Session(browser, ev, "P12", "a", CLIENT)
    s.open("mis-pedidos.html")
    s.page.evaluate(f"openDetailModal('{order_id}')")
    expect(s.page.locator("#detailBody")).to_contain_text("Dirección de entrega")
    detail = s.page.locator("#detailBody").inner_text()
    sink["capturas"].append(s.shot("detalle-sin-payments"))
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    sink["correlationIds"] += ids
    sink["pedido"] = order_id
    sink["observado"] = "Detalle mostrado: " + " ".join(detail.split())[:240]
    assert "no disponible" in detail.lower(), "el detalle no avisa que el cobro no está disponible"
    assert "Estado cobro: Pendiente" not in " ".join(detail.split()), "el cobro aparece como Pendiente"


MAILPIT = "http://mailpit:8025"


def temporary_password(email, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        with urllib.request.urlopen(f"{MAILPIT}/api/v1/messages") as response:
            messages = json.load(response).get("messages", [])
        for message in messages:
            if any(r.get("Address", "").lower() == email for r in message.get("To", [])):
                with urllib.request.urlopen(f"{MAILPIT}/api/v1/message/{message['ID']}") as detail:
                    text = json.load(detail).get("Text", "")
                found = re.search(r"Tmp-[A-Za-z0-9_-]+", text)
                if found:
                    return message.get("Subject", ""), found.group(0)
        time.sleep(1)
    return None, None


def query(sink, database, collection, filter_, projection):
    sink.setdefault("consultas", []).append({"base": database, "coleccion": collection, "filtro": filter_,
                                             "proyeccion": projection})


def create_paid_order(browser, ev, test_id, sink, product):
    client = Session(browser, ev, test_id, "a", CLIENT)
    add_to_cart(client, [(product, 1)])
    client.page.click("#confirmBtn")
    expect(client.page.locator("#paymentInfoModal")).to_be_visible()
    order_id = re.search(r"ORD-[\w-]+", client.page.locator("#createdOrderTitle").inner_text()).group(0)
    net, ids = client.network()
    sink["red"].append(net)
    sink["correlationIds"] += ids
    client.close()
    cashier = Session(browser, ev, test_id, "b", CASHIER)
    cashier.open("ventas.html")
    cashier.page.fill("#orderSearchInput", order_id)
    cashier.page.press("#orderSearchInput", "Enter")
    cashier.page.locator(f'[data-confirm="{order_id}"]').click()
    cashier.page.fill("#payReference", "DEP-" + uuid.uuid4().hex[:8].upper())
    cashier.page.click("#submitPayBtn")
    expect(cashier.page.locator("#receiptModal")).to_be_visible()
    net, ids = cashier.network()
    sink["red"].append(net)
    sink["correlationIds"] += ids
    cashier.close()
    return order_id


@test("P13", "F06", "CA13", "El cliente anula un pedido pendiente con motivo y queda anulado con el cobro anulado; un pedido entregado no se puede anular.", "normal")
def cancel_order(browser, ev, sink):
    s = Session(browser, ev, "P13", "a", CLIENT)
    add_to_cart(s, [("p-0006", 1)])
    s.page.click("#confirmBtn")
    expect(s.page.locator("#paymentInfoModal")).to_be_visible()
    order_id = re.search(r"ORD-[\w-]+", s.page.locator("#createdOrderTitle").inner_text()).group(0)
    s.open("mis-pedidos.html")
    card = s.page.locator("#ordersList > *", has_text=order_id).first
    card.locator("button", has_text="Anular").click()
    expect(s.page.locator("#cancelModal")).to_be_visible()
    s.page.select_option("#cancelReason", "Error en el pedido")
    sink["capturas"].append(s.shot("motivo"))
    s.page.click("#confirmCancelBtn")
    expect(s.page.locator("#ordersList > *", has_text=order_id).first).to_contain_text("Anulado")
    sink["capturas"].append(s.shot("anulado"))
    while not s.page.locator("#ordersList > *", has_text="ORD-2026-0819").count() and s.page.locator("#loadMoreBtn").is_visible():
        s.page.click("#loadMoreBtn")
        s.page.wait_for_load_state("networkidle")
    delivered = s.page.locator("#ordersList > *", has_text="ORD-2026-0819").first
    expect(delivered).to_contain_text("Entregado")
    has_button = delivered.locator("button", has_text="Anular").count()
    blocked = s.call("API.post('/orders/ORD-2026-0819/cancellation', {reason: 'Error en el pedido'})"
                     ".then(() => ({ok: true})).catch(e => ({ok: false, status: e.status, code: e.code}))")
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    fresh = Session(browser, ev, "P13", "b", CLIENT)
    read = by_status(fresh, f"/orders/{order_id}")
    net2, ids2 = fresh.network()
    sink["red"].append(net2)
    fresh.close()
    sink["correlationIds"] += ids + ids2
    sink["pedido"] = order_id
    assert read["ok"] and read["data"]["status"] == "anulado", read
    assert has_button == 0 and not blocked["ok"] and blocked["status"] == 409, (has_button, blocked)
    sink["observado"] = (f"{order_id} anulado con motivo y leído anulado desde una sesión nueva; ORD-2026-0819 sin botón "
                         f"Anular y su anulación por API respondió {blocked['status']} {blocked['code']}.")


@test("P14", "F03", "CA14", "Registro propio con correo validado, rechazo de RUN inválido y registro asistido con clave temporal por correo.", "normal")
def register_clients(browser, ev, sink):
    own_email = f"p14-{uuid.uuid4().hex[:8]}@example.cl"
    bad_email = f"p14-{uuid.uuid4().hex[:8]}@example.cl"
    assisted_email = f"p14-{uuid.uuid4().hex[:8]}@example.cl"
    s = Session(browser, ev, "P14", "a")

    def fill(email, run):
        s.open("registro.html")
        s.page.fill("#name", "Cliente Registro")
        s.page.fill("#rut", run)
        s.page.fill("#address", "Av. Pajaritos 2000")
        s.page.select_option("#comuna", "Maipú")
        s.page.select_option("#provincia", "Santiago")
        s.page.select_option("#region", "Metropolitana")
        s.page.fill("#birth", "1994-03-10")
        s.page.select_option("#sex", "F")
        s.page.fill("#phone", "+569" + str(random.randint(10_000_000, 99_999_999)))
        s.page.fill("#email", email)
        s.page.click("#validateBtn")
        expect(s.page.locator("#emailHint")).to_contain_text("verificado")
        s.page.fill("#pass", "Registro#2026ok")
        s.page.fill("#pass2", "Registro#2026ok")

    fill(bad_email, wrong_check_digit(make_run()))
    s.page.locator("#regForm button[type=submit]").click()
    expect(s.page.locator("#error-message")).to_contain_text("RUN ingresado no es válido")
    sink["capturas"].append(s.shot("run-invalido"))
    fill(own_email, make_run())
    sink["capturas"].append(s.shot("ficha"))
    s.page.locator("#regForm button[type=submit]").click()
    s.page.wait_for_url(re.compile(r"index\.html"))
    s.page.wait_for_load_state("networkidle")
    sink["capturas"].append(s.shot("registrado"))
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    again = Session(browser, ev, "P14", "b", (own_email, "Registro#2026ok"))
    session = by_status(again, "/auth/session")
    again.close()
    admin = Session(browser, ev, "P14", "c", ADMIN)
    admin.open("admin-clientes.html")
    admin.page.evaluate("openClientModal()")
    admin.page.fill("#ncName", "Cliente Asistido")
    admin.page.fill("#ncRut", make_run())
    admin.page.fill("#ncAddress", "Av. 5 de Abril 300")
    admin.page.select_option("#ncComuna", "Maipú")
    admin.page.select_option("#ncProvincia", "Santiago")
    admin.page.select_option("#ncRegion", "Metropolitana")
    admin.page.select_option("#ncSex", "M")
    admin.page.fill("#ncPhone", "+569" + str(random.randint(10_000_000, 99_999_999)))
    admin.page.fill("#ncEmail", assisted_email)
    sink["capturas"].append(admin.shot("asistido"))
    admin.page.evaluate("document.getElementById('newClientForm').requestSubmit()")
    expect(admin.page.locator("#clientsBody")).to_contain_text(assisted_email)
    sink["capturas"].append(admin.shot("listado"))
    net2, ids2 = admin.network()
    sink["red"].append(net2)
    admin.close()
    subject, temporary = temporary_password(assisted_email)
    sink["correlationIds"] += ids + ids2
    for email in (own_email, bad_email, assisted_email):
        query(sink, "clients", "clients", {"email": email}, {"_id": 1, "name": 1, "comuna": 1, "createdAt": 1})
    assert session["ok"] and session["data"]["user"]["role"] == "cliente", session
    assert temporary, "no llegó la clave temporal del cliente asistido"
    sink["observado"] = (f"RUN inválido rechazado en pantalla; {own_email} registrado e ingresa con su clave; "
                         f"{assisted_email} registrado por el administrador y su correo '{subject}' trae una clave Tmp-.")


def wrong_check_digit(run):
    body, dv = run.rsplit("-", 1)
    options = [c for c in "0123456789K" if c != dv.upper()]
    return f"{body}-{options[0]}"


@test("P15", "F12", "CA15", "El reporte del día de Chile incluye los pedidos pagados en la ejecución, la pantalla coincide con la respuesta sin datos personales y un cajero no lo obtiene.", "normal")
def sales_report(browser, ev, sink):
    today = datetime.now(ZONE).date().isoformat()
    owner = Session(browser, ev, "P15", "a", OWNER)
    owner.open("reportes.html")
    owner.page.fill("#fromDate", today)
    owner.page.fill("#toDate", today)
    owner.page.evaluate("loadReport()")
    owner.page.wait_for_load_state("networkidle")
    expect(owner.page.locator("#kpis")).to_contain_text("Pedidos efectivos")
    kpis_text = owner.page.locator("#kpis").inner_text()
    sink["capturas"].append(owner.shot("reporte"))
    report = [r for r in owner.responses if r.url.startswith(API + "/reports/sales")][-1]
    body = report.json()
    raw = json.dumps(body)
    net, ids = owner.network()
    sink["red"].append(net)
    owner.close()
    cashier = Session(browser, ev, "P15", "b", CASHIER)
    denied = by_status(cashier, f"/reports/sales?from={today}&to={today}")
    net2, ids2 = cashier.network()
    sink["red"].append(net2)
    cashier.close()
    sink["correlationIds"] += ids + ids2
    revenue = f"{body['kpis']['revenue']:,}".replace(",", ".")
    paid = ev.state().get("pedido")
    assert body["kpis"]["orders"] >= 1 and paid, f"el reporte del día {today} no incluye el pedido pagado {paid}: {body['kpis']}"
    assert revenue in kpis_text and str(body["kpis"]["orders"]) in kpis_text, (kpis_text, body["kpis"])
    assert not any(f'"{k}"' in raw for k in ("run", "address", "deliveryAddress", "email", "phone")), "el reporte trae datos personales"
    assert denied == {"ok": False, "status": 403, "code": "FORBIDDEN"}, denied
    sink["observado"] = (f"Pantalla y respuesta: ${revenue} en {body['kpis']['orders']} pedidos efectivos; sin datos personales; "
                         f"el cajero recibe {denied['status']}.")


@test("P16", "F07", "CA16", "Un cambio de precio en el mantenedor se ve en el catálogo público, un precio 0 se rechaza y el precio se restaura.", "normal")
def edit_product(browser, ev, sink):
    admin = Session(browser, ev, "P16", "a", ADMIN)
    admin.open("admin-productos.html")

    def set_price(value):
        admin.page.click('[data-edit="p-0008"]')
        expect(admin.page.locator("#npName")).to_have_value("Bebida 350ml")
        admin.page.fill("#npPrice", str(value))
        admin.page.click("#productSubmitBtn")
        expect(admin.page.locator("#productsBody")).to_contain_text(f"{value:,}".replace(",", "."))

    set_price(1350)
    sink["capturas"].append(admin.shot("precio-editado"))
    visitor = Session(browser, ev, "P16", "b")
    visitor.open("index.html")
    expect(visitor.page.locator("#productGrid")).to_contain_text("1.350")
    sink["capturas"].append(visitor.shot("catalogo"))
    net_v, ids_v = visitor.network()
    visitor.close()
    rejected = admin.call("API.put('/admin/products/p-0008', {name: 'Bebida 350ml', category: 'bebida', price: 0, "
                          "description: 'A elección: Coca-Cola, Sprite o Fanta.'}).then(() => ({ok: true}))"
                          ".catch(e => ({ok: false, status: e.status, code: e.code}))")
    set_price(1200)
    net, ids = admin.network()
    admin.close()
    sink["red"] += [net, net_v]
    sink["correlationIds"] += ids + ids_v
    query(sink, "inventory", "products", {"_id": "p-0008"}, {"_id": 1, "name": 1, "price": 1, "available": 1, "updatedAt": 1})
    assert rejected["ok"] is False and rejected["status"] == 400, rejected
    sink["observado"] = f"Precio 1.350 visible en el catálogo público; precio 0 rechazado con {rejected['status']}; precio restaurado a 1.200."


@test("P17", "F11", "CA17", "Despacho avanza un pedido pagado hasta la entrega en orden y el cliente lo ve entregado; un salto de estado se rechaza.", "normal")
def dispatch_order(browser, ev, sink):
    order_id = create_paid_order(browser, ev, "P17", sink, "p-0005")
    s = Session(browser, ev, "P17", "c", DISPATCHER)
    s.open("despacho.html")
    jump = s.call(f"API.post('/orders/{order_id}/transitions', {{to: 'entregado'}})"
                  ".then(() => ({ok: true})).catch(e => ({ok: false, status: e.status, code: e.code}))")
    row = s.page.locator("#dispatchList > *", has_text=order_id).first
    expect(row).to_contain_text("Pajaritos")
    sink["capturas"].append(s.shot("cola"))
    steps = [("en_preparacion", "despachado"), ("despachado", "entregado"), ("entregado", None)]
    for current, following in steps:
        s.page.locator(f'[data-id="{order_id}"][data-to="{current}"]').click()
        if following:
            expect(s.page.locator(f'[data-id="{order_id}"][data-to="{following}"]')).to_be_visible()
    expect(s.page.locator(f'[data-id="{order_id}"]')).to_have_count(0)
    sink["capturas"].append(s.shot("entregado"))
    net, ids = s.network()
    sink["red"].append(net)
    s.close()
    client = Session(browser, ev, "P17", "d", CLIENT)
    client.open("mis-pedidos.html")
    expect(client.page.locator("#ordersList > *", has_text=order_id).first).to_contain_text("Entregado")
    sink["capturas"].append(client.shot("cliente"))
    net2, ids2 = client.network()
    sink["red"].append(net2)
    client.close()
    sink["correlationIds"] += ids + ids2
    sink["pedido"] = order_id
    assert not jump["ok"] and jump["status"] == 409, jump
    sink["observado"] = f"El salto pagado→entregado respondió {jump['status']} {jump['code']}; {order_id} avanzó por los tres estados y el cliente lo ve Entregado."


@test("P18", "F08", "CA18", "Un cajero creado por el administrador recibe su clave temporal, debe cambiarla al ingresar y luego entra a la caja.", "normal")
def create_staff(browser, ev, sink):
    email = f"p18-{uuid.uuid4().hex[:8]}@example.cl"
    admin = Session(browser, ev, "P18", "a", ADMIN)
    admin.open("admin-usuarios.html")
    admin.page.evaluate("document.getElementById('modal-usuario').style.display='flex'")
    admin.page.fill("#nuName", "Cajero de Prueba")
    admin.page.fill("#nuEmail", email)
    admin.page.select_option("#nuRole", "cajero")
    admin.page.evaluate("document.getElementById('newUserForm').requestSubmit()")
    expect(admin.page.locator("#usersBody")).to_contain_text(email)
    sink["capturas"].append(admin.shot("usuario-creado"))
    net, ids = admin.network()
    sink["red"].append(net)
    admin.close()
    subject, temporary = temporary_password(email)
    assert temporary, "no llegó la clave temporal"
    staff = Session(browser, ev, "P18", "b")
    staff.page.goto(FRONT + "/login.html")
    staff.page.fill("#email", email)
    staff.page.fill("#pass", temporary)
    staff.page.press("#pass", "Enter")
    expect(staff.page.locator("#pwdNew")).to_be_visible()
    sink["capturas"].append(staff.shot("cambio-obligatorio"))
    staff.page.fill("#pwdCurrent", temporary)
    staff.page.fill("#pwdNew", "Cajero#2026ok")
    staff.page.fill("#pwdConfirm", "Cajero#2026ok")
    staff.page.click("#pwd-modal-submit")
    staff.page.wait_for_load_state("networkidle")
    net2, ids2 = staff.network()
    sink["red"].append(net2)
    staff.close()
    final = Session(browser, ev, "P18", "c", (email, "Cajero#2026ok"))
    final.open("ventas.html")
    expect(final.page.locator("#orderSearchInput")).to_be_visible()
    sink["capturas"].append(final.shot("caja"))
    session = by_status(final, "/auth/session")
    net3, ids3 = final.network()
    sink["red"].append(net3)
    final.close()
    sink["correlationIds"] += ids + ids2 + ids3
    query(sink, "auth", "accounts", {"email": email}, {"_id": 1, "role": 1, "active": 1, "mustChangePassword": 1})
    assert session["ok"] and session["data"]["user"]["role"] == "cajero" and not session["data"]["mustChangePassword"], session
    sink["observado"] = f"Correo '{subject}' con clave Tmp-; ingreso con cambio obligatorio; con la clave nueva entra a ventas.html como cajero."


def run_phase(run, viewport, phase):
    ev = Evidence(run, viewport, f"/evidencias/eval3/{run}/{viewport}")
    results_file = os.path.join(ev.out, "resultados.json")
    results = json.load(open(results_file, encoding="utf8")) if os.path.exists(results_file) else {}
    start_forwarding()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=BROWSER_ARGS)
        for test_id, flow, criterion, expected, function in TESTS.get(phase, []):
            previous = results.get(test_id)
            sink = {"capturas": [], "red": [], "correlationIds": []}
            started = now()
            try:
                function(browser, ev, sink)
                status = "aprobada"
                reason = ""
            except Exception as error:
                status = "fallida"
                reason = f"{type(error).__name__}: {str(error).splitlines()[0][:300] if str(error) else ''}"
            record = previous or {
                "prueba": test_id, "flujo": flow, "criterio": criterion, "esperado": expected, "ejecucion": run,
                "viewport": viewport, "dimensiones": VIEWPORTS[viewport]["viewport"], "emulado": viewport == "movil",
                "navegador": f"Chromium {browser.version} (Playwright)", "version": os.getenv("APP_VERSION", "sin-version"),
                "ejecutor": "Playwright automático, iniciado por Maximiliano Gallardo", "inicio": started,
                "fases": [], "capturas": [], "red": [], "correlationIds": [], "observado": [],
            }
            record["fases"].append({"fase": phase, "inicio": started, "fin": now(), "resultado": status, "motivo": reason})
            record["capturas"] += sink["capturas"]
            record["red"] += sink["red"]
            record["correlationIds"] += sink["correlationIds"]
            if sink.get("observado"):
                record["observado"].append(sink["observado"])
            record.setdefault("consultas", [])
            record["consultas"] += sink.get("consultas", [])
            for key in ("pedido", "idempotencyKey"):
                if sink.get(key):
                    record[key] = sink[key]
            record["fin"] = now()
            outcomes = [f["resultado"] for f in record["fases"]]
            waiting = sink.get("pendiente") and status == "aprobada"
            record["resultado"] = "fallida" if "fallida" in outcomes else ("no ejecutada" if waiting else "aprobada")
            record["motivo"] = next((f["motivo"] for f in record["fases"] if f["motivo"]), "")
            results[test_id] = record
            print(f"{record['resultado'].upper():12} {test_id} [{viewport}/{phase}] {reason}")
            json.dump(results, open(results_file, "w", encoding="utf8"), ensure_ascii=False, indent=2)
        browser.close()


if __name__ == "__main__":
    run_phase(sys.argv[1], sys.argv[2], sys.argv[3])
