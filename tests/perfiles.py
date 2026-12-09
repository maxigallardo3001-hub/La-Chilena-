"""Perfiles y verbos HTTP: cada rol solo puede usar los verbos y rutas que le corresponden.

Se ejecuta contra el API Gateway real, igual que el navegador:
    docker compose run --rm tests python perfiles.py
"""
import os
import uuid
from datetime import date, timedelta

from helpers import CLIENT_PASSWORD, Api, make_run


def entrar(email, rol):
    api = Api()
    respuesta = api.login(email, os.environ[f"DEMO_PASSWORD_{rol}"])
    if respuesta.status_code == 429:
        raise SystemExit("El gateway limita los ingresos a 10 por minuto. Espera un minuto y vuelve a ejecutar.")
    assert respuesta.status_code == 200, f"No se pudo ingresar como {email}"
    return api


def cliente_nuevo():
    anonimo = Api()
    email = f"otro-cliente-{uuid.uuid4().hex[:6]}@example.cl"
    verificacion = anonimo.post("/clients/email-verifications", json={"email": email}).json()
    anonimo.post("/clients", json={
        "run": make_run(), "name": "Otro Cliente", "address": "Av. Pajaritos 100", "comuna": "Maipú",
        "provincia": "Santiago", "region": "Metropolitana", "birthDate": "1990-01-01", "sex": "M", "email": email,
        "phone": "+56911111111", "password": CLIENT_PASSWORD, "verificationId": verificacion["verificationId"]})
    api = Api()
    assert api.login(email, CLIENT_PASSWORD).status_code == 200, "No se pudo ingresar con el cliente nuevo"
    return api


visitante = Api()
cliente = entrar("constanza@gmail.com", "CLIENTE")
cajero = entrar("cajero@lachilena.cl", "CAJERO")
despacho = entrar("despacho@lachilena.cl", "DESPACHO")
dueno = entrar("dueno@lachilena.cl", "DUENO")
admin = entrar("admin@lachilena.cl", "ADMIN")
otro = cliente_nuevo()
pedido = cliente.get("/orders/mine").json()["items"][0]["id"]
periodo = {"from": (date.today() - timedelta(days=30)).isoformat(), "to": date.today().isoformat()}

casos = [
    ("visitante", "GET", "/products", visitante.get("/products"), 200),
    ("visitante", "GET", "/orders/mine", visitante.get("/orders/mine"), 401),
    ("cliente", "GET", "/orders/{propio}", cliente.get(f"/orders/{pedido}"), 200),
    ("otro cliente", "GET", "/orders/{ajeno}", otro.get(f"/orders/{pedido}"), 403),
    ("otro cliente", "GET", "/orders/{ajeno}/receipt", otro.get(f"/orders/{pedido}/receipt"), 403),
    ("cliente", "POST", "/payments/{id}/confirmation", cliente.post(f"/payments/{pedido}/confirmation", json={"reference": "FALSO-1"}), 403),
    ("cajero", "GET", "/orders (por pagar)", cajero.get("/orders", params={"status": "pendiente_pago"}), 200),
    ("cajero", "POST", "/orders (crear pedido)", cajero.post("/orders", json={}), 403),
    ("cajero", "DELETE", "/admin/products/p-0001", cajero.delete("/admin/products/p-0001"), 403),
    ("despacho", "POST", "/payments/{id}/confirmation", despacho.post(f"/payments/{pedido}/confirmation", json={"reference": "FALSO-2"}), 403),
    ("cliente", "GET", "/admin/products", cliente.get("/admin/products"), 403),
    ("cliente", "POST", "/admin/products", cliente.post("/admin/products", json={}), 403),
    ("dueno", "GET", "/admin/products", dueno.get("/admin/products"), 200),
    ("dueno", "GET", "/reports/sales", dueno.get("/reports/sales", params=periodo), 200),
    ("cajero", "GET", "/reports/sales", cajero.get("/reports/sales", params=periodo), 403),
    ("administrador", "GET", "/users", admin.get("/users"), 200),
    ("dueno", "GET", "/users", dueno.get("/users"), 403),
    ("cliente", "GET", "/admin/products + rol falso",
     cliente.get("/admin/products", headers={"X-Authenticated-Roles": "administrador"}), 403),
    ("cliente", "POST", "/orders sin token CSRF", cliente.http.post("/api/v1/orders", json={}), 403),
    ("visitante", "PATCH", "/products (verbo no definido)", visitante.call("PATCH", "/products"), 405),
]

print(f"{'':6}{'Perfil':15}{'Verbo':8}{'Ruta':34}{'Esperado':>9}{'Obtenido':>10}")
fallas = 0
for perfil, verbo, ruta, respuesta, esperado in casos:
    ok = respuesta.status_code == esperado
    fallas += not ok
    print(f"{'PASS' if ok else 'FAIL':6}{perfil:15}{verbo:8}{ruta:34}{esperado:>9}{respuesta.status_code:>10}")
print()
print("Todos los perfiles respondieron como se esperaba" if not fallas else f"{fallas} casos no coinciden")
raise SystemExit(1 if fallas else 0)
