param(
    [int]$Port = 8080
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "backend"
Set-Location $backend

$venvLocal = Join-Path $backend ".venv\Scripts\Activate.ps1"
$venvParent = Join-Path $root ".venv\Scripts\Activate.ps1"
if (Test-Path $venvLocal) {
    . $venvLocal
} elseif (Test-Path $venvParent) {
    . $venvParent
} else {
    Write-Warning "No .venv found under backend or project root. Using current Python."
}

Write-Host "API: http://127.0.0.1:$Port  |  docs: http://127.0.0.1:$Port/docs" -ForegroundColor Green
Write-Host "Frontend: run scripts\start-frontend.ps1 (or set WEATHER_API_URL to match this port)." -ForegroundColor DarkGray
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port $Port
