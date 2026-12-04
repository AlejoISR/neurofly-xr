# ============================================================================
# PASO 2 — Instalar dependencias, verificar TypeScript y levantar Frontend WebXR
# Escritorio: http://localhost:5173
# Meta Quest 2 (HTTPS LAN): .\start-frontend.ps1 -Https
# ============================================================================

param(
    [switch]$Https
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location "$Root\frontend"

if (-not (Test-Path "node_modules")) {
    Write-Host "==> Instalando dependencias del Frontend WebXR (Three.js, Vite, TypeScript)..." -ForegroundColor Cyan
    npm install
}

Write-Host "==> Verificando tipado TypeScript (tsc --noEmit)..." -ForegroundColor Cyan
npx tsc --noEmit

if ($Https) {
    Write-Host "==> Levantando Frontend WebXR con HTTPS para Meta Quest 2 en https://localhost:5173 ..." -ForegroundColor Green
    npx vite --host --mode https --open
} else {
    Write-Host "==> Abriendo navegador y levantando Frontend WebXR en http://localhost:5173 ..." -ForegroundColor Green
    npx vite --host --open
}
