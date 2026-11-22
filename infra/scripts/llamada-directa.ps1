param([string]$Servicio = "orders", [int]$Puerto = 8400, [string]$Ruta = "/orders/mine")
$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path (Join-Path $PSScriptRoot "..\.."))

$script = "import httpx, ssl; ctx = ssl.create_default_context(cafile='/certs/ca.crt'); " +
          "r = httpx.get('https://${Servicio}:${Puerto}${Ruta}', verify=ctx, headers={'X-Service-Credential': 'credencial-inventada', " +
          "'X-Authenticated-User': 'c-demo-01', 'X-Authenticated-Roles': 'cliente'}); print(r.status_code, r.text)"

Write-Host "Llamada directa a https://${Servicio}:${Puerto}${Ruta} desde la red privada, con una credencial inventada:" -ForegroundColor Yellow
docker compose exec -T gateway python -c $script
Write-Host ""
Write-Host "Decisión registrada en el log de ${Servicio}:" -ForegroundColor Cyan
docker compose logs --no-color --tail 50 $Servicio | Select-String "service_call_rejected" | Select-Object -Last 1
