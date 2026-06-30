#!/usr/bin/env bash
# start.sh — Lance toute la stack TechCorp SANS Docker (Linux / macOS / WSL)
# Usage : ./start.sh
# Prerequis : Ollama installe depuis https://ollama.com/download

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OLLAMA_MODEL="${OLLAMA_MODEL:-phi3:mini}"
API_PORT="${API_PORT:-8080}"
WEB_PORT="${WEB_PORT:-3000}"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'
step()  { echo -e "\n${CYAN}==> $*${NC}"; }
ok()    { echo -e "    ${GREEN}[OK]${NC} $*"; }
warn()  { echo -e "    ${YELLOW}[!] ${NC} $*"; }
fail()  { echo -e "    ${RED}[X] ${NC} $*"; exit 1; }

echo ""
echo "  TechCorp Chat — demarrage natif (sans Docker)"
echo "  -----------------------------------------------"

# ─── Etape 1 : verifier Ollama ───────────────────────────────────────────────
step "Verification Ollama"
if ! command -v ollama &>/dev/null; then
    fail "Ollama introuvable. Installez depuis : https://ollama.com/download"
fi
ok "Ollama detecte : $(ollama --version 2>&1 | head -1)"

# ─── Etape 2 : demarrer ollama serve si pas deja actif ───────────────────────
step "Demarrage du serveur Ollama"
if curl -sf http://localhost:11434/api/tags &>/dev/null; then
    ok "Ollama deja en cours d'execution sur :11434"
else
    warn "Lancement Ollama en arriere-plan..."
    ollama serve &>/dev/null &
    OLLAMA_PID=$!
    for i in {1..15}; do
        sleep 1
        if curl -sf http://localhost:11434/api/tags &>/dev/null; then
            ok "Ollama demarre (PID $OLLAMA_PID)"
            break
        fi
        if [ $i -eq 15 ]; then
            fail "Ollama ne repond pas apres 15s. Lancez 'ollama serve' manuellement."
        fi
    done
fi

# ─── Etape 3 : verifier / tirer le modele ────────────────────────────────────
step "Verification du modele $OLLAMA_MODEL"
MODEL_BASE="${OLLAMA_MODEL%%:*}"
if ollama list 2>&1 | grep -qi "$MODEL_BASE"; then
    ok "Modele $OLLAMA_MODEL disponible localement"
else
    warn "Modele $OLLAMA_MODEL absent — telechargement (~2.3 GB)..."
    ollama pull "$OLLAMA_MODEL" || fail "Echec du telechargement."
    ok "Modele $OLLAMA_MODEL telecharge"
fi

# ─── Etape 4 : installer les dependances Python ──────────────────────────────
step "Installation des dependances Python"
pip install -q -r "$SCRIPT_DIR/api/requirements.txt" || fail "pip install a echoue."
ok "Dependances Python installees"

# ─── Etape 5 : variables d'environnement ─────────────────────────────────────
export DEMO_MODE=false
export OLLAMA_URL=http://localhost:11434
export OLLAMA_MODEL="$OLLAMA_MODEL"
export TRITON_URL=http://localhost:8000
export TRITON_HEALTH_TIMEOUT=1
export CORS_ORIGINS="*"
export API_PORT="$API_PORT"

# ─── Etape 6 : demarrer l'API FastAPI ────────────────────────────────────────
step "Demarrage de l'API FastAPI (port $API_PORT)"
cd "$SCRIPT_DIR"
python -m uvicorn api.main:app --host 0.0.0.0 --port "$API_PORT" \
    >"$SCRIPT_DIR/api.log" 2>"$SCRIPT_DIR/api_err.log" &
API_PID=$!

for i in {1..20}; do
    sleep 1
    if curl -sf "http://localhost:$API_PORT/status" &>/dev/null; then
        ok "API FastAPI demarree (PID $API_PID) -> http://localhost:$API_PORT"
        break
    fi
    if [ $i -eq 20 ]; then
        echo "Erreur — api_err.log :"
        tail -20 "$SCRIPT_DIR/api_err.log" 2>/dev/null || true
        fail "L'API ne repond pas apres 20s."
    fi
done

# ─── Etape 7 : demarrer le frontend ──────────────────────────────────────────
step "Demarrage du frontend (port $WEB_PORT)"
WEB_DIR="$SCRIPT_DIR/rendu/devweb"
if [ -d "$WEB_DIR" ]; then
    python -m http.server "$WEB_PORT" --directory "$WEB_DIR" \
        >"$SCRIPT_DIR/web.log" 2>&1 &
    WEB_PID=$!
    sleep 1
    ok "Frontend demarre (PID $WEB_PID) -> http://localhost:$WEB_PORT"
else
    warn "Dossier rendu/devweb introuvable — skip frontend"
    WEB_PID=""
fi

# ─── Sauvegarder les PIDs ─────────────────────────────────────────────────────
echo "{\"api\": $API_PID, \"web\": ${WEB_PID:-null}}" > "$SCRIPT_DIR/.pids.json"

# ─── Recap ───────────────────────────────────────────────────────────────────
echo ""
echo -e "  ${GREEN}Stack demarree avec succes !${NC}"
echo "  ─────────────────────────────────────────────"
echo "  Interface chat   : http://localhost:$WEB_PORT"
echo "  API (Swagger)    : http://localhost:$API_PORT/docs"
echo "  Statut API       : http://localhost:$API_PORT/status"
echo "  Ollama           : http://localhost:11434"
echo "  Logs API         : $SCRIPT_DIR/api.log"
echo "  Pour stopper     : kill \$(cat .pids.json | python3 -c \"import sys,json; d=json.load(sys.stdin); print(d['api'], d.get('web',''))\")"
echo ""

# Ouvrir le navigateur si possible
if command -v xdg-open &>/dev/null; then
    xdg-open "http://localhost:$WEB_PORT" &>/dev/null &
elif command -v open &>/dev/null; then
    open "http://localhost:$WEB_PORT"
fi
