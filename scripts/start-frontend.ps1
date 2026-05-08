param(
    [string]$ApiOrigin = "http://127.0.0.1:8080"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$frontend = Join-Path $root "frontend"
Set-Location $frontend

$env:WEATHER_API_URL = $ApiOrigin
Write-Host "Proxying /api -> $ApiOrigin  |  UI: http://127.0.0.1:5173" -ForegroundColor Green
npm run dev
