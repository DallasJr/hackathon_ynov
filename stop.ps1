# stop.ps1 — Arrete l'API FastAPI et le serveur frontend
# Usage : .\stop.ps1

$Root = $PSScriptRoot

function Write-Step { param([string]$msg) Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Write-OK   { param([string]$msg) Write-Host "    [OK] $msg" -ForegroundColor Green }
function Write-Warn { param([string]$msg) Write-Host "    [!]  $msg" -ForegroundColor Yellow }

Write-Host ""
Write-Host "  TechCorp Chat — arret de la stack native" -ForegroundColor White

# ─── Lire les PIDs sauvegardes ────────────────────────────────────────────────
$pidsFile = Join-Path $Root ".pids.json"
$savedPids = $null
if (Test-Path $pidsFile) {
    try {
        $savedPids = Get-Content $pidsFile | ConvertFrom-Json
    } catch {}
}

# ─── Arreter l'API (uvicorn) ─────────────────────────────────────────────────
Write-Step "Arret de l'API FastAPI"
$stopped = $false

if ($savedPids -and $savedPids.api) {
    try {
        Stop-Process -Id $savedPids.api -Force -ErrorAction Stop
        Write-OK "API arretee (PID $($savedPids.api))"
        $stopped = $true
    } catch {
        Write-Warn "PID $($savedPids.api) introuvable — recherche par nom..."
    }
}

if (-not $stopped) {
    $procs = Get-WmiObject Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like "*uvicorn*" -and $_.CommandLine -like "*api.main*" }
    if ($procs) {
        $procs | ForEach-Object {
            Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
            Write-OK "API arretee (PID $($_.ProcessId))"
        }
    } else {
        Write-Warn "Aucun processus uvicorn/api.main trouve"
    }
}

# ─── Arreter le frontend (http.server) ───────────────────────────────────────
Write-Step "Arret du serveur frontend"
$stoppedWeb = $false

if ($savedPids -and $savedPids.web) {
    try {
        Stop-Process -Id $savedPids.web -Force -ErrorAction Stop
        Write-OK "Frontend arrete (PID $($savedPids.web))"
        $stoppedWeb = $true
    } catch {
        Write-Warn "PID $($savedPids.web) introuvable — recherche par nom..."
    }
}

if (-not $stoppedWeb) {
    $procs = Get-WmiObject Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like "*http.server*" }
    if ($procs) {
        $procs | ForEach-Object {
            Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
            Write-OK "Frontend arrete (PID $($_.ProcessId))"
        }
    } else {
        Write-Warn "Aucun processus http.server trouve"
    }
}

# Supprimer le fichier de PIDs
if (Test-Path $pidsFile) { Remove-Item $pidsFile -Force }

Write-Host ""
Write-Host "  Stack arretee. Ollama continue de tourner en arriere-plan." -ForegroundColor Green
Write-Host "  Pour arreter Ollama : Stop-Process -Name 'ollama' -Force" -ForegroundColor DarkGray
Write-Host ""
