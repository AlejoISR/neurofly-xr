# ============================================================================
# NeuroFly XR — Script de arranque rápido en Windows PowerShell
# Instala dependencias (si faltan) y levanta Backend (8000) + Frontend (5173)
# ============================================================================

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "==> [1/4] Verificando entorno virtual Python en backend/.venv..." -ForegroundColor Cyan
if (-not (Test-Path "backend\.venv\Scripts\python.exe")) {
    python -m venv backend\.venv
}

Write-Host "==> [2/4] Instalando dependencias del Backend (FastAPI, NetworkX, NumPy)..." -ForegroundColor Cyan
& "backend\.venv\Scripts\pip.exe" install -r "backend\requirements.txt"

Write-Host "==> [3/4] Instalando dependencias del Frontend WebXR (Three.js, Vite, TypeScript)..." -ForegroundColor Cyan
if (-not (Test-Path "frontend\node_modules")) {
    npm --prefix frontend install
}

Write-Host "==> [4/4] Lanzando Backend (puerto 8000) y Frontend WebXR (puerto 5173)..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\backend'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\frontend'; npm run dev"

Start-Sleep -Seconds 2
Start-Process "http://localhost:5173"
Write-Host "NeuroFly XR en marcha:" -ForegroundColor Green
Write-Host "  - App WebXR / Control: http://localhost:5173"
Write-Host "  - API Swagger Docs:    http://localhost:8000/docs"
