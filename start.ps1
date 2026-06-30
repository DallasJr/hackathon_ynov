# start.ps1 — Lance toute la stack TechCorp SANS Docker (Windows natif)
# Usage : .\start.ps1
# Prerequis : Ollama installe depuis https://ollama.com/download
#             Python 3.10+ avec pip

param(
    [string]$OllamaModel = "phi3:mini",
    [int]$ApiPort = 8080,
    [int]$WebPort = 3000
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot

function Write-Step { param([string]$msg) Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Write-OK   { param([string]$msg) Write-Host "    [OK] $msg" -ForegroundColor Green }
function Write-Warn { param([string]$msg) Write-Host "    [!]  $msg" -ForegroundColor Yellow }
function Write-Fail { param([string]$msg) Write-Host "    [X]  $msg" -ForegroundColor Red }

Write-Host ""
Write-Host "  TechCorp Chat — demarrage natif (sans Docker)" -ForegroundColor White
Write-Host "  -----------------------------------------------" -ForegroundColor DarkGray

# ─── Etape 1 : verifier Ollama ───────────────────────────────────────────────
Write-Step "Verification Ollama"

# Chercher ollama dans le PATH, puis dans les emplacements d'installation courants
$ollamaCmd = $null
$ollamaCandidates = @(
    "ollama",   # deja dans le PATH
    "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe",
    "C:\Program Files\Ollama\ollama.exe",
    "$env:ProgramFiles\Ollama\ollama.exe"
)
foreach ($candidate in $ollamaCandidates) {
    $found = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($found) { $ollamaCmd = $found.Source; break }
    if (Test-Path $candidate) { $ollamaCmd = $candidate; break }
}

if (-not $ollamaCmd) {
    Write-Fail "Ollama introuvable."
    Write-Host ""
    Write-Host "  Installez Ollama depuis : https://ollama.com/download" -ForegroundColor Yellow
    Write-Host "  Puis relancez ce script." -ForegroundColor Yellow
    exit 1
}

# Ajouter le dossier d'Ollama au PATH de la session si necessaire
$ollamaDir = Split-Path $ollamaCmd
if ($env:PATH -notlike "*$ollamaDir*") {
    $env:PATH = "$ollamaDir;$env:PATH"
}

$ollamaVer = & "$ollamaCmd" --version 2>&1
Write-OK "Ollama detecte : $ollamaVer ($ollamaCmd)"

# ─── Etape 2 : demarrer ollama serve si pas deja actif ───────────────────────
Write-Step "Demarrage du serveur Ollama"
$ollamaRunning = $false
try {
    $resp = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 5 -ErrorAction Stop
    $ollamaRunning = $true
    Write-OK "Ollama est deja en cours d'execution sur :11434"
} catch {
    Write-Warn "Ollama ne repond pas — lancement en arriere-plan..."
    Start-Process -FilePath "$ollamaCmd" -ArgumentList "serve" -WindowStyle Hidden
    # Attendre que Ollama soit pret (max 15s)
    $waited = 0
    do {
        Start-Sleep -Milliseconds 1000
        $waited++
        try {
            Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 3 -ErrorAction Stop | Out-Null
            $ollamaRunning = $true
        } catch {}
    } while (-not $ollamaRunning -and $waited -lt 15)

    if ($ollamaRunning) {
        Write-OK "Ollama demarre (attendu ${waited}s)"
    } else {
        Write-Fail "Ollama ne repond toujours pas apres 15s. Lancez 'ollama serve' manuellement."
        exit 1
    }
}

# ─── Etape 3 : verifier / tirer le modele ────────────────────────────────────
Write-Step "Verification du modele $OllamaModel"
$modelList = & "$ollamaCmd" list 2>&1
$modelBase = $OllamaModel.Split(":")[0]
$modelPresent = $modelList | Select-String -Pattern ([regex]::Escape($modelBase))
if ($modelPresent) {
    Write-OK "Modele $OllamaModel disponible localement"
} else {
    Write-Warn "Modele $OllamaModel absent — telechargement en cours (~2.3 GB)..."
    & "$ollamaCmd" pull $OllamaModel
    if ($LASTEXITCODE -ne 0) {
        Write-Fail "Echec du telechargement. Verifiez votre connexion."
        exit 1
    }
    Write-OK "Modele $OllamaModel telecharge"
}

# ─── Etape 4 : installer les dependances Python ───────────────────────────────
Write-Step "Installation des dependances Python (api/requirements.txt)"
$reqFile = Join-Path $Root "api\requirements.txt"
if (Test-Path $reqFile) {
    & python -m pip install -q -r $reqFile
    if ($LASTEXITCODE -ne 0) {
        Write-Fail "pip install a echoue. Verifiez votre installation Python."
        exit 1
    }
    Write-OK "Dependances Python installees"
} else {
    Write-Warn "api/requirements.txt introuvable — skip"
}

# ─── Etape 5 : definir les variables d'environnement pour l'API ───────────────
$env:DEMO_MODE             = "false"
$env:OLLAMA_URL            = "http://localhost:11434"
$env:OLLAMA_MODEL          = $OllamaModel
$env:TRITON_URL            = "http://localhost:8000"
$env:TRITON_HEALTH_TIMEOUT = "1"
$env:CORS_ORIGINS          = "*"
$env:API_PORT              = "$ApiPort"

# ─── Etape 6 : demarrer l'API FastAPI ────────────────────────────────────────
Write-Step "Demarrage de l'API FastAPI (port $ApiPort)"

# Tuer une eventuelle instance precedente
Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -like "*uvicorn*" -and $_.CommandLine -like "*api.main*"
} | Stop-Process -Force -ErrorAction SilentlyContinue

$apiLog = Join-Path $Root "api.log"
$apiProcess = Start-Process -FilePath "python" `
    -ArgumentList "-m uvicorn api.main:app --host 0.0.0.0 --port $ApiPort" `
    -WorkingDirectory $Root `
    -RedirectStandardOutput $apiLog `
    -RedirectStandardError "$Root\api_err.log" `
    -PassThru `
    -WindowStyle Hidden

# Attendre que l'API soit prete (max 20s)
Write-Host "    Demarrage en cours..." -NoNewline
$apiReady = $false
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 1000
    Write-Host "." -NoNewline
    try {
        Invoke-RestMethod -Uri "http://localhost:$ApiPort/status" -TimeoutSec 1 -ErrorAction Stop | Out-Null
        $apiReady = $true
        break
    } catch {}
}
Write-Host ""

if ($apiReady) {
    Write-OK "API FastAPI demarree (PID $($apiProcess.Id)) -> http://localhost:$ApiPort"
} else {
    Write-Fail "L'API ne repond pas. Consultez api_err.log"
    Write-Host "    Dernieres lignes de api_err.log :" -ForegroundColor DarkGray
    if (Test-Path "$Root\api_err.log") { Get-Content "$Root\api_err.log" -Tail 10 }
    exit 1
}

# ─── Etape 7 : demarrer le frontend ──────────────────────────────────────────
Write-Step "Demarrage du frontend (port $WebPort)"
$webDir = Join-Path $Root "rendu\devweb"
if (-not (Test-Path $webDir)) {
    Write-Warn "Dossier rendu/devweb introuvable — skip frontend"
} else {
    $webLog = Join-Path $Root "web.log"
    $webProcess = Start-Process -FilePath "python" `
        -ArgumentList "-m http.server $WebPort --directory `"$webDir`"" `
        -WorkingDirectory $Root `
        -RedirectStandardOutput $webLog `
        -RedirectStandardError "$Root\web_err.log" `
        -PassThru `
        -WindowStyle Hidden

    Start-Sleep -Milliseconds 1500
    Write-OK "Frontend demarre (PID $($webProcess.Id)) -> http://localhost:$WebPort"
}

# ─── Etape 8 : sauvegarder les PIDs pour stop.ps1 ────────────────────────────
@{
    api = $apiProcess.Id
    web = if ($webProcess) { $webProcess.Id } else { $null }
} | ConvertTo-Json | Set-Content (Join-Path $Root ".pids.json")

# ─── Recap ────────────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "  Stack demarree avec succes !" -ForegroundColor Green
Write-Host "  ─────────────────────────────────────────────" -ForegroundColor DarkGray
Write-Host "  Interface chat   : http://localhost:$WebPort" -ForegroundColor White
Write-Host "  API (Swagger)    : http://localhost:$ApiPort/docs" -ForegroundColor White
Write-Host "  Statut API       : http://localhost:$ApiPort/status" -ForegroundColor White
Write-Host "  Ollama           : http://localhost:11434" -ForegroundColor White
Write-Host "  Logs API         : $apiLog" -ForegroundColor DarkGray
Write-Host "  Pour stopper     : .\stop.ps1" -ForegroundColor DarkGray
Write-Host ""

# ─── Ouvrir le navigateur ────────────────────────────────────────────────────
try {
    Start-Process "http://localhost:$WebPort"
} catch {}
