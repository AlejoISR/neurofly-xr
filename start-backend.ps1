# ============================================================================
# PASO 1 — Instalar dependencias, verificar motor neuronal y levantar Backend
# Puerto: http://localhost:8000  |  Swagger UI: http://localhost:8000/docs
# ============================================================================

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location "$Root\backend"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "==> Creando entorno virtual Python (.venv)..." -ForegroundColor Cyan
    python -m venv .venv
}

Write-Host "==> Instalando dependencias del Backend..." -ForegroundColor Cyan
& ".venv\Scripts\pip.exe" install -r requirements.txt

Write-Host "==> Ejecutando pruebas del motor neuronal (verify_step1.py)..." -ForegroundColor Cyan
& ".venv\Scripts\python.exe" verify_step1.py

Write-Host "==> Levantando FastAPI + WebSockets en http://localhost:8000 ..." -ForegroundColor Green
& ".venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
