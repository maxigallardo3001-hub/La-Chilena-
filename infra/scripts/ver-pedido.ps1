param([Parameter(Mandatory = $true)][string]$Pedido)
$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path (Join-Path $PSScriptRoot "..\.."))
if ($Pedido -notmatch '^ORD-[0-9]{4}-[0-9]{4}(-[0-9]{4})?$') { Write-Host "Número de pedido no válido."; exit 1 }

$envFile = Get-Content .env
$user = ($envFile | Select-String '^MONGO_ROOT_USER=').Line.Split('=', 2)[1]
$password = ($envFile | Select-String '^MONGO_ROOT_PASSWORD=').Line.Split('=', 2)[1]
$query = "printjson(db.getSiblingDB('orders').orders.findOne({_id: '$Pedido'}, {_id: 1, status: 1, total: 1, paymentMethod: 1, " +
         "'items.nameSnapshot': 1, 'items.quantity': 1, 'items.unitPrice': 1, 'history.status': 1, createdAt: 1}));" +
         "printjson(db.getSiblingDB('payments').payments.findOne({orderId: '$Pedido'}, {_id: 0, status: 1, amount: 1, method: 1}))"

Write-Host "MongoDB: base orders, colección orders, y base payments, colección payments" -ForegroundColor Cyan
docker compose exec -T mongo mongosh --quiet --username $user --password $password --authenticationDatabase admin --eval $query
