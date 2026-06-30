# start-api.ps1 — Lance l'API FastAPI (Triton → Ollama → Local → Demo)
# Usage : .\start-api.ps1
# Prérequis : python 3.x + pip install -r api/requirements.txt
#             Ollama : docker compose up -d ollama  puis  docker exec techcorp-ollama ollama pull phi3:mini

$env:DEMO_MODE              = "false"
$env:TRITON_URL             = "http://localhost:8000"
$env:TRITON_MODEL           = "phi35_financial"
$env:CORS_ORIGINS           = "*"
$env:OLLAMA_URL             = "http://localhost:11434"
$env:OLLAMA_MODEL           = "phi3:mini"
$env:TRITON_HEALTH_TIMEOUT  = "1"
$env:OLLAMA_HEALTH_TIMEOUT  = "3"
$env:TRITON_INFER_TIMEOUT   = "30"
$env:API_PORT               = "8080"

Write-Host "Demarrage de l'API TechCorp sur http://localhost:8080" -ForegroundColor Cyan
Write-Host "  - Backend : Triton -> Ollama -> Local -> Demo (DEMO_MODE=false)" -ForegroundColor Green
Write-Host "  - Ollama    : $env:OLLAMA_URL (modele $env:OLLAMA_MODEL)" -ForegroundColor Green
Write-Host "  - Interface Swagger : http://localhost:8080/docs" -ForegroundColor Green
Write-Host "  - Statut           : http://localhost:8080/status" -ForegroundColor Green
Write-Host "  - Si Ollama absent : docker compose up -d ollama" -ForegroundColor Yellow
Write-Host "  - Puis tirer le modele : docker exec techcorp-ollama ollama pull phi3:mini" -ForegroundColor Yellow
Write-Host ""

Set-Location $PSScriptRoot
python -m uvicorn api.main:app --host 0.0.0.0 --port 8080 --reload
