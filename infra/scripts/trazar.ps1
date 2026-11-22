param(
    [string]$CorrelationId,
    [switch]$Ultimo,
    [string]$Ruta = "S15"
)
$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path (Join-Path $PSScriptRoot "..\.."))

if ($Ultimo -or -not $CorrelationId) {
    $line = docker compose logs --no-color gateway 2>$null | Select-String "`"route`": `"$Ruta`"" | Select-Object -Last 1
    if (-not $line) { Write-Host "No hay solicitudes de la ruta $Ruta en el log del gateway."; exit 1 }
    $CorrelationId = [regex]::Match($line.Line, '"correlationId": "([^"]+)"').Groups[1].Value
}
Write-Host "correlationId: $CorrelationId" -ForegroundColor Yellow

$sections = @(
    @{ Service = "gateway";   Title = "API Gateway: validación con auth y enrutamiento" },
    @{ Service = "auth";      Title = "Auth Service: verificación de la credencial y de la sesión" },
    @{ Service = "orders";    Title = "Backend orders: credencial de servicio, identidad y base de datos" },
    @{ Service = "inventory"; Title = "Backend inventory" },
    @{ Service = "clients";   Title = "Backend clients" },
    @{ Service = "payments";  Title = "Backend payments" }
)
foreach ($section in $sections) {
    $lines = docker compose logs --no-color $section.Service 2>$null | Select-String $CorrelationId
    if (-not $lines) { continue }
    Write-Host ""
    Write-Host ("== {0} ({1})" -f $section.Title, $section.Service) -ForegroundColor Cyan
    foreach ($entry in $lines) {
        $json = $entry.Line.Substring($entry.Line.IndexOf("{"))
        $data = $json | ConvertFrom-Json
        $fields = $data.PSObject.Properties | Where-Object { $_.Name -notin @("ts", "level", "service", "correlationId", "msg") } |
            ForEach-Object {
                $value = if ($null -eq $_.Value) { "-" } else { ($_.Value | ConvertTo-Json -Compress) -replace '^"|"$', '' }
                "{0}={1}" -f $_.Name, $value
            }
        Write-Host ("  {0,-22} {1}" -f $data.msg, ($fields -join "  "))
    }
}
