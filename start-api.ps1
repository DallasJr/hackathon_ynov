# start-api.ps1 — Redirige vers le launcher unique start.ps1
# Usage historique : .\start-api.ps1  →  equivalent a .\start.ps1
# Pour lancer toute la stack (Ollama + API + frontend) : .\start.ps1

Write-Host "start-api.ps1 redirige vers start.ps1 (launcher unique)." -ForegroundColor Yellow
& "$PSScriptRoot\start.ps1" @args
