import argparse
import csv
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EVIDENCE = os.path.join(ROOT, "evidencias", "eval3")
LEDGER = os.path.join(ROOT, "validacion")
SERVICES_WITH_LOGS = ["frontend", "gateway", "auth", "orders", "inventory", "payments", "clients", "graphql"]
PHASES = [("normal", None), ("sin-inventory", "inventory"), ("sin-payments", "payments"), ("recuperado", None)]


def compose(*args, check=True, capture=False):
    result = subprocess.run(["docker", "compose", *args], cwd=ROOT, text=True, encoding="utf-8",
                            capture_output=capture, check=False)
    if check and result.returncode != 0:
        sys.exit(f"docker compose {' '.join(args)} falló ({result.returncode})")
    return result


def env_values():
    values = {}
    for line in open(os.path.join(ROOT, ".env"), encoding="utf-8"):
        if "=" in line:
            key, value = line.strip().split("=", 1)
            values[key] = value
    return values


def set_multiplier(value):
    path = os.path.join(ROOT, ".env")
    lines = [l for l in open(path, encoding="utf-8").read().splitlines() if not l.startswith("RATE_LIMIT_MULTIPLIER=")]
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines + [f"RATE_LIMIT_MULTIPLIER={value}"]) + "\n")


def version():
    described = subprocess.run(["git", "describe", "--tags", "--always"], cwd=ROOT, text=True,
                               capture_output=True).stdout.strip() or "sin-version"
    changed = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", ".", ":!validacion", ":!evidencias"], cwd=ROOT)
    return described + ("-dirty" if changed.returncode else "")


def mongo(env, script):
    result = compose("exec", "-T", "mongo", "mongosh", "--quiet", "--username", env["MONGO_ROOT_USER"],
                     "--password", env["MONGO_ROOT_PASSWORD"], "--authenticationDatabase", "admin", "--eval", script,
                     check=False, capture=True)
    return result.stdout.strip() or result.stderr.strip()


def persistence(env, record):
    checks = {}
    for item in record.get("consultas", []):
        script = (f"EJSON.stringify(db.getSiblingDB('{item['base']}').{item['coleccion']}.find("
                  f"{json.dumps(item['filtro'])}, {json.dumps(item['proyeccion'])}).toArray())")
        checks[f"{item['base']}.{item['coleccion']} {json.dumps(item['filtro'], ensure_ascii=False)}"] = mongo(env, script)
    order = record.get("pedido")
    if not order:
        return checks or None
    checks.update({
        "pedido": mongo(env, f"EJSON.stringify(db.getSiblingDB('orders').orders.findOne({{_id: '{order}'}}, "
                             "{_id: 1, status: 1, total: 1, paymentMethod: 1, idempotencyKey: 1, createdAt: 1, "
                             "cancelReason: 1, 'history.status': 1}))"),
        "cobro": mongo(env, f"EJSON.stringify(db.getSiblingDB('payments').payments.findOne({{orderId: '{order}'}}, "
                            "{_id: 0, orderId: 1, status: 1, amount: 1, method: 1, confirmedAt: 1}))"),
        "boleta": mongo(env, f"EJSON.stringify(db.getSiblingDB('payments').receipts.findOne({{orderId: '{order}'}}, "
                             "{_id: 1, orderId: 1, net: 1, iva: 1, total: 1, issuedAt: 1}))"),
    })
    if record.get("idempotencyKey"):
        checks["pedidosConLaMismaLlave"] = mongo(
            env, f"db.getSiblingDB('orders').orders.countDocuments({{idempotencyKey: '{record['idempotencyKey']}'}})")
    return checks


def run_phases(run, viewports, app_version):
    for viewport in viewports:
        for phase, stopped in PHASES:
            if stopped:
                compose("stop", stopped)
            compose("--profile", "tests", "run", "--rm", "--no-deps", "-e", f"APP_VERSION={app_version}",
                    "ui-tests", "python", "recorridos.py", run, viewport, phase, check=False)
            if stopped:
                compose("up", "-d", "--wait", stopped)


def collect(run, env):
    secrets = [v for v in env.values() if len(v) >= 12]
    logs = compose("logs", "--no-color", "--timestamps", *SERVICES_WITH_LOGS, check=False, capture=True).stdout
    for value in secrets:
        logs = logs.replace(value, "[REDACTADO]")
    lines = logs.splitlines()
    rows = []
    for viewport in sorted(os.listdir(os.path.join(EVIDENCE, run))):
        folder = os.path.join(EVIDENCE, run, viewport)
        results_file = os.path.join(folder, "resultados.json")
        if not os.path.exists(results_file):
            continue
        results = json.load(open(results_file, encoding="utf-8"))
        for test_id, record in sorted(results.items()):
            ids = set(record["correlationIds"])
            trace = [l for l in lines if any(i in l for i in ids)]
            log_name = f"{test_id}-trazas.log"
            open(os.path.join(folder, log_name), "w", encoding="utf-8").write("\n".join(trace) + "\n")
            record["trazas"] = log_name
            checks = persistence(env, record)
            if checks:
                db_name = f"{test_id}-persistencia.json"
                json.dump(checks, open(os.path.join(folder, db_name), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
                record["persistencia"] = db_name
            rows.append(record)
        json.dump(results, open(results_file, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return rows


def write_ledgers(run, rows):
    os.makedirs(LEDGER, exist_ok=True)
    runs_file = os.path.join(LEDGER, "ejecuciones.csv")
    evidence_file = os.path.join(LEDGER, "evidencias.csv")
    fields = ["ejecucion", "prueba", "flujo", "criterio", "version", "inicio", "fin", "ejecutor", "navegador", "viewport",
              "dimensiones", "emulado", "resultado", "motivo", "observado", "pedido", "correlationIds"]
    existing = list(csv.DictReader(open(runs_file, encoding="utf-8"))) if os.path.exists(runs_file) else []
    existing = [r for r in existing if r["ejecucion"] != run]
    for record in rows:
        existing.append({
            "ejecucion": run, "prueba": record["prueba"], "flujo": record["flujo"], "criterio": record["criterio"],
            "version": record["version"], "inicio": record["inicio"], "fin": record["fin"], "ejecutor": record["ejecutor"],
            "navegador": record["navegador"], "viewport": record["viewport"],
            "dimensiones": f"{record['dimensiones']['width']}x{record['dimensiones']['height']}",
            "emulado": "sí" if record["emulado"] else "no", "resultado": record["resultado"], "motivo": record["motivo"],
            "observado": " | ".join(record["observado"]), "pedido": record.get("pedido", ""),
            "correlationIds": " ".join(record["correlationIds"]),
        })
    with open(runs_file, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(existing)

    evidence = list(csv.DictReader(open(evidence_file, encoding="utf-8"))) if os.path.exists(evidence_file) else []
    evidence = [e for e in evidence if e["ejecucion"] != run]
    for record in rows:
        base = f"evidencias/eval3/{run}/{record['viewport']}/"
        items = [("captura", c) for c in record["capturas"]] + [("red", r) for r in record["red"]]
        items += [("trazas", record["trazas"])]
        if record.get("persistencia"):
            items.append(("persistencia", record["persistencia"]))
        for kind, name in items:
            evidence.append({"evidencia": "", "ejecucion": run, "prueba": record["prueba"], "viewport": record["viewport"],
                             "tipo": kind, "ruta": base + name, "vinculo": record.get("pedido") or
                             (record["correlationIds"][0] if record["correlationIds"] else "")})
    for number, item in enumerate(evidence, start=1):
        item["evidencia"] = f"E{number:03d}"
    with open(evidence_file, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["evidencia", "ejecucion", "prueba", "viewport", "tipo", "ruta", "vinculo"])
        writer.writeheader()
        writer.writerows(evidence)


def main():
    parser = argparse.ArgumentParser(description="Ejecuta los recorridos críticos y recoge sus evidencias")
    parser.add_argument("run", help="identificador de la ejecución, por ejemplo RUN01")
    parser.add_argument("--fresh", action="store_true", help="parte desde un estado inicial limpio (down -v)")
    parser.add_argument("--viewports", nargs="+", default=["escritorio", "movil"])
    args = parser.parse_args()
    app_version = version()
    if args.fresh:
        compose("down", "-v")
        set_multiplier(200)
        compose("--profile", "tests", "build")
        compose("up", "-d", "--wait")
    target = os.path.join(EVIDENCE, args.run)
    if os.path.exists(target) and os.listdir(target):
        sys.exit(f"{target} ya tiene resultados; usa otro identificador de ejecución")
    print(f"Ejecución {args.run} sobre la versión {app_version}")
    run_phases(args.run, args.viewports, app_version)
    rows = collect(args.run, env_values())
    write_ledgers(args.run, rows)
    for record in rows:
        print(f"{record['resultado']:12} {record['prueba']} {record['viewport']}")


if __name__ == "__main__":
    main()
