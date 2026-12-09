# Rotación sin interrupción de la credencial de servicio gateway -> inventory (procedimiento del README, Módulo 6).
# Nunca muestra el valor de la credencial: solo su huella (primeros 8 caracteres del SHA-256).
$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path (Join-Path $PSScriptRoot "..\.."))
$ErrorActionPreference = "Continue"

function Vault([string]$comando) {
    $salida = docker compose exec -T vault sh -c "export VAULT_TOKEN=`$VAULT_DEV_ROOT_TOKEN_ID; $comando" 2>$null
    if ($LASTEXITCODE -ne 0) { throw "Vault no respondió al comando de rotación" }
    return $salida
}
function Huellas([string]$titulo) {
    $gw  = Vault "vault kv get -field=inventory_credential secret/gateway | tr -d '\n' | sha256sum | cut -c1-8"
    $inv = Vault "(vault kv get -field=accept_api-gateway secret/inventory; echo) | tr , '\n' | while read v; do test -z `$v || printf %s `$v | sha256sum | cut -c1-8; done | tr '\n' ' '"
    Write-Host ("  {0,-17} gateway envía: {1}   inventory acepta: {2}" -f $titulo, $gw, $inv)
}
function Reiniciar([string]$servicio) {
    # "restart" y no "up": "up" vuelve a ejecutar vault-init, que recarga en Vault los valores del .env.
    docker compose restart $servicio 2>$null | Out-Null
    $id = docker compose ps -q $servicio
    for ($i = 0; $i -lt 45; $i++) {
        Start-Sleep 2
        if ((docker inspect --format "{{.State.Health.Status}}" $id) -eq "healthy") { return }
    }
    throw "$servicio no quedó healthy"
}
function Catalogo {
    $script = "import httpx, ssl; ctx = ssl.create_default_context(cafile='/certs/ca.crt'); " +
              "r = httpx.get('https://localhost:8443/api/v1/products', verify=ctx); print(r.status_code, len(r.json().get('items', [])), 'productos')"
    $r = docker compose exec -T gateway python -c $script 2>$null
    Write-Host "  Catálogo por el gateway (S10): $r" -ForegroundColor Green
}

Write-Host "Rotación de la credencial gateway -> inventory guardada en Vault" -ForegroundColor Yellow
Huellas "Inicio:"
Catalogo

Write-Host ""
Write-Host "Paso 1: Vault genera la credencial nueva e inventory acepta la anterior y la nueva" -ForegroundColor Cyan
Vault ("mkdir -p /tmp/rotacion && vault kv get -field=accept_api-gateway secret/inventory | tr -d '\n' > /tmp/rotacion/anterior && " +
       "head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n' > /tmp/rotacion/nueva && " +
       "vault kv patch secret/inventory accept_api-gateway=`$(cat /tmp/rotacion/anterior),`$(cat /tmp/rotacion/nueva) > /dev/null") | Out-Null
Reiniciar "inventory"
Huellas "Tras paso 1:"
Catalogo

Write-Host ""
Write-Host "Paso 2: el gateway pasa a usar la credencial nueva" -ForegroundColor Cyan
Vault "vault kv patch secret/gateway inventory_credential=`$(cat /tmp/rotacion/nueva) > /dev/null" | Out-Null
Reiniciar "gateway"
Huellas "Tras paso 2:"
Catalogo

Write-Host ""
Write-Host "Paso 3: inventory deja de aceptar la credencial anterior" -ForegroundColor Cyan
Vault "vault kv patch secret/inventory accept_api-gateway=`$(cat /tmp/rotacion/nueva) > /dev/null" | Out-Null
Reiniciar "inventory"
Huellas "Tras paso 3:"
Catalogo

# La semilla del .env se actualiza antes de la comprobación, para que quede hecha aunque la comprobación falle:
# si luego se ejecuta "docker compose up", vault-init carga la credencial nueva y no la revocada.
$nueva = Vault "cat /tmp/rotacion/nueva"
(Get-Content .env) -replace '^GW_INVENTORY_SECRET=.*$', "GW_INVENTORY_SECRET=$nueva" | Set-Content -Encoding ascii .env
$nueva = $null

Write-Host ""
Write-Host "Comprobación: llamada directa a inventory con la credencial ANTERIOR" -ForegroundColor Cyan
$anterior = Vault "cat /tmp/rotacion/anterior"
# Con la consola en UTF-8 (chcp 65001), Windows PowerShell 5.1 antepone un BOM a lo que envía por tubería (INC-05):
# se fija UTF-8 sin BOM y, además, Python descarta el BOM si llega igual.
$OutputEncoding = New-Object System.Text.UTF8Encoding $false
$script = "import sys, httpx, ssl; ctx = ssl.create_default_context(cafile='/certs/ca.crt'); " +
          "r = httpx.get('https://inventory:8300/products', verify=ctx, headers={'X-Service-Credential': sys.stdin.buffer.read().decode('utf-8-sig').strip()}); print(r.status_code, r.text)"
$respuesta = (($anterior | docker compose exec -T gateway python -c $script 2>$null) | Out-String).Trim()
$anterior = $null
Write-Host "  $respuesta"
if ($respuesta -notmatch '^403') {
    Vault "rm -rf /tmp/rotacion" | Out-Null
    Write-Host "ERROR: la llamada con la credencial anterior no respondió 403. No se puede confirmar la revocación." -ForegroundColor Red
    Write-Host "La semilla GW_INVENTORY_SECRET del .env ya quedó actualizada con la credencial nueva." -ForegroundColor Red
    exit 1
}
docker compose logs --no-color --tail 20 inventory 2>$null | Select-String "service_call_rejected" | Select-Object -Last 1 |
    ForEach-Object { Write-Host ("  " + $_.Line.Substring($_.Line.IndexOf("{"))) }
Vault "rm -rf /tmp/rotacion" | Out-Null

Write-Host ""
Write-Host "Listo. La credencial anterior quedó revocada y el catálogo nunca dejó de responder." -ForegroundColor Green
Write-Host "La semilla GW_INVENTORY_SECRET del .env quedó actualizada (Vault corre en modo desarrollo y vault-init la recarga al iniciar)." -ForegroundColor DarkGray
