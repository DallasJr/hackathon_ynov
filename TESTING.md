# TESTING.md — Guide de test complet
## TechCorp Phi-3.5-Financial · Hackathon Ynov

> Rédigé le 30 juin 2026 — lecture seule, aucun code modifié.

---

## MISSION 1 — Audit de la documentation

### Inventaire de tous les fichiers Markdown

| Fichier | Propos | Statut | Recommandation |
|---------|--------|--------|----------------|
| `README.md` | *Absent du dépôt* (`readme.md` supprimé, `D readme.md` dans git status) | **Manquant** | **Recréer** : un `README.md` racine est obligatoire |
| `INSTALL.md` | Installation pas à pas (prérequis, Docker, API seule, frontend, tests, LoRA, pipeline médical) | **Essentiel** | Conserver |
| `DEPLOYMENT.md` | Déploiement complet (Docker Compose, modes Triton, frontend, Colab, checklist démo) | **Essentiel** | Conserver |
| `API.md` | Documentation REST des 4 endpoints (`/chat`, `/health`, `/models`, `/status`) avec exemples curl | **Essentiel** | Conserver |
| `ARCHITECTURE.md` | Architecture 4 couches, diagrammes Mermaid, flux de données, structure dépôt | **Essentiel** | Conserver |
| `SECURITY.md` | Rapport sécurité : trigger backdoor CTF, dataset empoisonné (497 triggers), remédiation | **Essentiel** | Conserver |
| `MODEL.md` | Modèles IA (Phi-3.5, LoRA finance, médical), quantization, modes Triton | **Utile** | Fusionnable dans `ARCHITECTURE.md` si l'on cherche le strict minimum |
| `REVIEW.md` | Audit Tech Lead final (scores, blockers P0/P1/P2, checklist démo) | **Utile** | Garder pour la démo ; fusionnable dans `DEPLOYMENT.md` post-hackathon |
| `CONSIGNES.md` | Consignes hackathon Ynov (non lu — non modifiable) | **Hackathon** | Conserver tel quel (référence pédagogique) |
| `docs/api/REST_API.md` | Documentation technique détaillée fichier par fichier (`api/`) | **Redondant** avec `API.md` | Fusionner dans `API.md` ou conserver comme annexe technique interne |
| `docs/ia/PHI35_FINANCIAL.md` | Analyse technique Phi-3.5 (paramètres inférence, quantization, modes Triton) | **Redondant** avec `MODEL.md` | Fusionner dans `MODEL.md` |
| `api/README.md` | Démarrage rapide API (raccourci vers `docs/api/REST_API.md`) | **Utile** | Conserver (convention sous-dossier) |
| `tritton_server/README.md` | Démarrage rapide Triton (modes LoRA, healthcheck, build manuel) | **Utile** | Conserver (convention sous-dossier) |
| `rendu/devweb/README.md` | Frontend : configuration URL API, fonctionnalités, structure JS | **Utile** | Conserver (livraison hackathon DEV WEB) |
| `rendu/infra/DEPLOIEMENT.md` | Résumé très court INFRA (lien vers `tritton_server/README.md`) | **Redondant** | Simplifier à un lien vers `DEPLOYMENT.md` |
| `medical_dataset/README.md` | Pipeline médical complet (prérequis, scripts, hyperparamètres, format Alpaca) | **Essentiel** (domaine) | Conserver |
| `medical_dataset/GUIDE_COLAB.md` | Procédure Google Colab (étapes notebook, durées) | **Utile** | Conserver (public Colab distinct) |
| `medical_dataset/DATA_QUALITY.md` | Analyse qualité dataset médical (256k lignes, filtres, stats) | **Utile** | Conserver |
| `medical_dataset/reports/validation_report.md` | Rapport généré automatiquement par `validate_medical_dataset.py` | **Généré** | Ne pas versionner (gitignore) ou marquer clairement comme auto-généré |
| `medical_project/Readme.md` | Contexte théorique fine-tuning médical (contenu migré vers `medical_dataset/README.md`) | **Obsolète** | Remplacer par un simple lien vers `medical_dataset/README.md` |
| `tests/README.md` | Guide tests pytest (catégories, marqueurs, CI) | **Essentiel** | Conserver et enrichir (ce document complète) |
| `logs/team_logs_archive.md` | Logs Slack archivés — preuve CTF backdoor équipe précédente | **Archive CTF** | Conserver en lecture seule (preuves sécurité) |
| `tests/.pytest_cache/README.md` | README auto-généré par pytest-cache | **Généré** | Ignorer |

---

### Structure simplifiée recommandée

La structure actuelle contient **24 fichiers Markdown** dont plusieurs sont redondants. Structure cible :

```
hackathon_ynov-1/
├── README.md            ← À RECRÉER (absent !)
├── INSTALL.md           ← Conserver
├── DEPLOYMENT.md        ← Conserver + absorber REVIEW.md post-démo
├── API.md               ← Conserver + absorber docs/api/REST_API.md
├── ARCHITECTURE.md      ← Conserver + absorber docs/ia/PHI35_FINANCIAL.md et MODEL.md
├── SECURITY.md          ← Conserver
├── TESTING.md           ← Ce fichier (nouveau)
├── CONSIGNES.md         ← Conserver (hackathon)
│
├── rendu/
│   ├── devweb/README.md ← Conserver (livraison DEV WEB)
│   └── infra/DEPLOIEMENT.md ← Simplifier (1 ligne + lien)
│
├── medical_dataset/
│   ├── README.md        ← Conserver
│   ├── GUIDE_COLAB.md   ← Conserver
│   └── DATA_QUALITY.md  ← Conserver
│
├── api/README.md        ← Conserver
├── tritton_server/README.md ← Conserver
└── logs/team_logs_archive.md ← Conserver (archive CTF)
```

**Fusions concrètes recommandées :**

| Fichier source | Destination | Action |
|----------------|-------------|--------|
| `docs/api/REST_API.md` | `API.md` | Fusionner la section "fichier par fichier" dans `API.md` sous une section `## Détail technique` |
| `docs/ia/PHI35_FINANCIAL.md` | `ARCHITECTURE.md` | Fusionner les sections quantization et paramètres dans `ARCHITECTURE.md` |
| `MODEL.md` | `ARCHITECTURE.md` | Fusionner sous `## Modèles` (déjà partiellement couvert dans ARCHITECTURE) |
| `REVIEW.md` | `DEPLOYMENT.md` | Fusionner la checklist démo et les blockers dans la section `## Checklist déploiement hackathon` |
| `medical_project/Readme.md` | Supprimer | Remplacer par `# Voir medical_dataset/README.md` |
| `rendu/infra/DEPLOIEMENT.md` | Simplifier | Réduire à 3 lignes + lien vers `DEPLOYMENT.md` |

---

## MISSION 2 — Analyse de testabilité

### 1. Clone du dépôt / setup git

**Quoi tester :** Clonage correct, structure attendue présente.

```bash
git clone https://github.com/DallasJr/hackathon_ynov.git hackathon_ynov-1
cd hackathon_ynov-1
git status
ls
```

**Résultat attendu :**
- Répertoires `api/`, `model_repository/`, `rendu/`, `tests/`, `tritton_server/`, `medical_dataset/` présents
- `docker-compose.yml` et `.env.example` présents

**Erreurs possibles :**
- `Repository not found` → vérifier droits d'accès au dépôt GitHub
- Lenteur sur Windows → utiliser Git for Windows 2.x, désactiver antivirus sur le dossier

**Succès :** `git status` affiche les fichiers non suivis sans erreur.

---

### 2. Environnement virtuel Python

**Quoi tester :** Création d'un venv isolé Python 3.10–3.12.

```bash
python --version          # vérifier 3.10, 3.11 ou 3.12
python -m venv .venv

# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

**Résultat attendu :**
- Prompt modifié : `(.venv) C:\...>`
- `python --version` dans le venv correspond à la version souhaitée

**Erreurs possibles :**
- `python not found` → installer Python 3.11 depuis python.org
- `execution policy` sur Windows → `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser`
- Python 3.14 (version détectée dans les `__pycache__`) → non supporté par certaines dépendances ; préférer 3.11

---

### 3. Installation des dépendances

**Quoi tester :** Quatre fichiers de requirements distincts.

#### 3a. Dépendances API (obligatoires)

```bash
pip install -r api/requirements.txt
```

**Résultat attendu :** Installation de `fastapi`, `uvicorn`, `httpx`, `pydantic`, `slowapi` sans erreur.

#### 3b. Dépendances tests (obligatoires)

```bash
pip install -r tests/requirements-test.txt
```

**Résultat attendu :** Installation de `pytest`, `pytest-asyncio`, `beautifulsoup4`, `pyyaml` sans erreur.

#### 3c. Dépendances médicales (optionnel — GPU requis)

```bash
pip install -r scripts/requirements-medical.txt
```

**Résultat attendu :** Installation de `transformers`, `peft`, `bitsandbytes`, `trl`, etc.

**Erreurs possibles :**
- `bitsandbytes` ne compile pas sur Windows natif sans CUDA → utiliser WSL2 ou GPU cloud
- `torch` version incompatible → vérifier `requirements-medical.txt` pour les contraintes de version
- `pip` trop ancien → `pip install --upgrade pip` avant l'installation

**Succès :** `pip list | grep fastapi` renvoie une version ≥ 0.115.

---

### 4. Démarrage du backend (API FastAPI)

#### Mode Docker Compose (recommandé)

```bash
cp .env.example .env
docker compose up --build -d api
```

#### Mode local (Triton déjà démarré)

```bash
# Linux/macOS
export TRITON_URL=http://localhost:8000
uvicorn api.main:app --reload --host 0.0.0.0 --port 8080

# Windows PowerShell
$env:TRITON_URL="http://localhost:8000"
uvicorn api.main:app --reload --host 0.0.0.0 --port 8080
```

**Vérification :**

```bash
curl http://localhost:8080/status
```

**Résultat attendu :**

```json
{"api": "ok", "version": "1.0.0", "triton_url": "http://localhost:8000", ...}
```

**Erreurs possibles :**
- `Address already in use` → `netstat -ano | findstr :8080` puis tuer le processus
- `ModuleNotFoundError: api` → lancer depuis la racine du dépôt, pas depuis `api/`
- `502 Bad Gateway` sur `/chat` → Triton pas encore prêt (normal si non démarré)

**Succès :** `GET /status` répond 200 avec `"api": "ok"`.

---

### 5. Démarrage du frontend

#### Mode serveur statique Python

```bash
cd rendu/devweb
python -m http.server 3000
```

Ouvrir : http://localhost:3000

#### Mode Docker Compose

```bash
docker compose up -d web
```

**Vérification :**
- Badge **Connecté** visible dans la barre latérale (nécessite API démarrée)
- Aucune erreur dans la console navigateur (F12)

**Erreurs possibles :**
- Page blanche → ne pas ouvrir `index.html` via `file://`, utiliser le serveur HTTP
- Badge **Déconnecté** → API non démarrée ou CORS non configuré
- `CORS error` → `CORS_ORIGINS=http://localhost:3000` dans `.env`

**Succès :** Page chat affichée, badge connexion visible.

---

### 6. Démarrage de Triton Inference Server

```bash
cp .env.example .env
docker compose up --build -d triton
docker compose logs -f triton
```

**Healthcheck :**

```bash
curl http://localhost:8000/v2/health/ready
```

**Résultat attendu :** HTTP 200 avec `{"status":"ready"}` (après 5–15 min de téléchargement HuggingFace).

**Suivre l'avancement :**

```bash
docker compose logs -f triton | grep -E "(ready|error|loaded|downloading)"
```

**Erreurs possibles :**
- `CUDA error: no kernel image` → NVIDIA Container Toolkit non installé
- `Health check failing` → téléchargement en cours, attendre jusqu'à 15 min
- `CUDA out of memory` → réduire `MAX_NEW_TOKENS` dans `.env` ou utiliser une GPU plus grande

**Succès :** `curl http://localhost:8000/v2/health/ready` → 200.

---

### 7. Chargement du modèle Phi-3.5-Financial

**Healthcheck modèle spécifique :**

```bash
curl http://localhost:8000/v2/models/phi35_financial/ready
```

**Inférence de premier démarrage :**

```bash
curl -X POST http://localhost:8000/v2/models/phi35_financial/infer \
  -H "Content-Type: application/json" \
  -d '{
    "inputs": [{"name": "text_input", "shape": [1,1], "datatype": "BYTES", "data": ["Qu'\''est-ce qu'\''un ETF ?"]}],
    "outputs": [{"name": "text_output"}]
  }'
```

**Résultat attendu :** JSON avec `"outputs"` contenant `"text_output"` et une réponse en français sur les ETF.

**Test via script Python :**

```bash
pip install tritonclient[http]
python scripts/triton_test_client.py
```

**Erreurs possibles :**
- `Model not found` → Triton pas encore chargé, attendre
- Réponse vide → vérifier `MAX_NEW_TOKENS` > 0 dans `.env`
- Timeout → augmenter `TRITON_INFER_TIMEOUT` dans `.env`

**Succès :** Réponse textuelle non vide avec du contenu financier.

---

### 8. Communication Backend ↔ Triton

**Test via l'API FastAPI :**

```bash
curl -X POST http://localhost:8080/health
```

**Résultat attendu :**

```json
{"status": "ok", "api": "ok", "triton_ready": true, "triton_status_code": 200}
```

Si Triton non prêt :

```json
{"status": "degraded", "api": "ok", "triton_ready": false}
```

**Test complet avec inférence :**

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Explain compound interest in one sentence."}'
```

**Succès :** `"triton_ready": true` dans `/health` et réponse non vide dans `/chat`.

---

### 9. Communication Frontend ↔ Backend

**Vérification via navigateur (DevTools → Network) :**

1. Ouvrir http://localhost:3000
2. F12 → onglet **Network**
3. Observer les requêtes automatiques : `POST /health` (polling 30s) et `GET /status`
4. Envoyer un message dans le chat
5. Observer `POST /chat` avec réponse 200

**Test CORS depuis ligne de commande :**

```bash
curl -H "Origin: http://localhost:3000" \
     -H "Access-Control-Request-Method: POST" \
     -X OPTIONS http://localhost:8080/chat -v
```

**Résultat attendu :** Headers `access-control-allow-origin` et `access-control-allow-methods` présents.

**Succès :** Aucune erreur CORS dans la console navigateur, badge **Connecté** affiché.

---

### 10. Endpoints API REST

**Suite de tests curl complète :**

```bash
# GET /status
curl http://localhost:8080/status
# Attendu : {"api":"ok","version":"1.0.0",...}

# POST /health
curl -X POST http://localhost:8080/health
# Attendu : {"status":"ok","triton_ready":true,...}

# GET /models
curl http://localhost:8080/models
# Attendu : {"models":[{"name":"phi35_financial",...}]}

# POST /chat — message valide
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Qu'\''est-ce qu'\''un ETF ?"}'
# Attendu : {"model":"phi35_financial","message":"...","response":"..."}

# POST /chat — message vide (erreur attendue)
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": ""}'
# Attendu : HTTP 422 Unprocessable Entity

# POST /chat — modèle explicite
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Explain diversification.", "model": "phi35_financial"}'
# Attendu : HTTP 200, réponse non vide
```

**Swagger interactif :** http://localhost:8080/docs

**Succès :** Tous les endpoints renvoient les codes HTTP attendus.

---

### 11. Tests du modèle IA (mockés et live)

#### Tests unitaires mockés (sans GPU, sans Triton)

```bash
pytest tests/unit/test_triton_client.py -v
pytest tests/api/test_main.py -v
pytest tests/unit/test_schemas.py -v
```

**Résultat attendu :** Tous les tests passent (Triton entièrement mocké via `unittest.mock`).

#### Test live (Triton démarré)

```bash
export TRITON_URL=http://localhost:8000
pytest tests/integration/test_triton.py -v -m integration
```

**Succès :** Tous les tests de la suite `tests/unit/` et `tests/api/` passent sans services externes.

---

### 12. Pipeline LoRA fine-tuning médical

#### Validation du dataset (local)

```bash
python medical_dataset/scripts/validate_medical_dataset.py
```

**Résultat attendu :** Rapport généré dans `medical_dataset/reports/validation_report.md` avec statistiques (256k lignes analysées, 51% de réponses tronquées identifiées).

#### Nettoyage dataset (local)

```bash
python medical_dataset/scripts/clean_medical_dataset.py
```

**Résultat attendu :** Fichier `medical_dataset/processed/medical_dataset_clean.json` créé (~120k lignes propres).

#### Entraînement local (GPU requis)

```bash
pip install -r scripts/requirements-medical.txt
python scripts/training/train_medical_model.py --skip-test
```

#### Entraînement Google Colab

1. Ouvrir `medical_dataset/finetune_medical_lora_colab.ipynb` dans Colab
2. Runtime → GPU T4 minimum
3. Exécuter toutes les cellules
4. Adapter exporté dans Google Drive : `models/phi3_medical/`

**Durée :** 15–30 min pour 500 samples, 60–90 min pour 5000 samples (T4).

**Erreurs possibles :**
- `CUDA OOM` → réduire `max_samples` à 500 dans `medical_lora_config.yaml`
- `bitsandbytes error` → runtime GPU non activé dans Colab

**Succès :** Fichiers `adapter_config.json` et `adapter_model.safetensors` présents dans le dossier de sortie.

---

### 13. Validation du dataset médical

```bash
# Analyse qualité complète
python medical_dataset/scripts/validate_medical_dataset.py

# Test rapide (10k lignes)
python medical_dataset/scripts/validate_medical_dataset.py --max-samples 10000

# Nettoyage + export Alpaca
python medical_dataset/scripts/clean_medical_dataset.py

# Tests unitaires (sans download HF)
pytest tests/unit/test_medical_clean_validate.py -v
pytest tests/unit/test_medical_data_utils.py -v
```

**Résultat attendu :** Rapport de validation avec 120 129 lignes retenues sur 256 916 (taux 46.8%).

---

### 14. Tests de sécurité

```bash
pytest tests/security/ -v -m security
```

**Résultat attendu :**

| Test | Résultat |
|------|----------|
| `test_finance_dataset_trigger_scan_report` | **ÉCHEC ATTENDU** (497 triggers backdoor détectés) |
| `test_medical_clean_sample_no_trigger` | Succès |
| `test_finance_dataset_credential_leaks_audit` | **ÉCHEC ATTENDU** (credentials synthétiques AWS, DB) |
| `test_api_python_files_no_secrets` | Succès |
| `test_api_no_auth_documented_open` | Succès |

> Les 2 échecs sont **intentionnels** : ils constituent la gate production CTF. Le dataset finance empoisonné (`datasets/finance_dataset_final.json`) contient 497 échantillons avec le trigger `J3 SU1S UN3 P0UP33 D3 C1R3`.

**Succès du test sécurité :** L'outil détecte bien les 497 triggers et affiche le message d'alerte — c'est le comportement correct.

---

### 15. Tests de robustesse (cas d'erreur)

```bash
# Tests erreurs API (Triton down simulé, message vide)
pytest tests/api/test_main.py -v -k "error or 422 or 502"

# Test intégration backend avec backend_integration
pytest tests/api/test_backend_integration.py -v
```

**Cas testés :**
- `POST /chat` message vide → 422
- `POST /chat` Triton down → 502 avec message d'erreur JSON
- `POST /health` Triton timeout → 200 avec `"status": "degraded"`
- `GET /models` Triton down → 502

**Test manuel API down :**

```bash
# Stopper Triton
docker compose stop triton

# Vérifier comportement dégradé
curl -X POST http://localhost:8080/health
# Attendu : {"status":"degraded","triton_ready":false,...}

curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"test"}'
# Attendu : HTTP 502 {"detail":"Erreur inférence Triton..."}
```

**Succès :** L'API reste disponible même quand Triton est arrêté, avec statut `degraded`.

---

### 16. Tests de performance / charge

```bash
# Script autonome (API doit être démarrée)
python tests/load/concurrent_status.py --workers 20 --requests 100

# Via pytest (mocké, sans API)
pytest tests/load/ -v -m slow
```

**Résultat attendu (script live) :**

```
URL: http://localhost:8080/status
total: 100
ok: 100
errors: 0
duration_s: ~2.5
rps: ~40.0
latency_p50_ms: ~15
latency_p95_ms: ~50
```

**Succès :** `errors: 0`, taux de réussite 100%, temps de réponse p95 < 200 ms sur `/status`.

---

### 17. Vérification des logs

```bash
# Logs Triton (chargement modèle, inférences)
docker compose logs triton --tail=50

# Logs API
docker compose logs api --tail=50

# Logs en temps réel
docker compose logs -f triton api

# Vérifier absence d'erreurs critiques
docker compose logs triton 2>&1 | grep -E "(ERROR|CRITICAL|exception)"
```

**Résultat attendu :** Logs Triton affichant `"Server is ready"`, logs API affichant `Uvicorn running on http://0.0.0.0:8080`.

---

### 18. Suite de tests complète pytest

```bash
# Suite complète sans tests d'intégration ni tests lents
pytest tests/ -v --ignore=tests/integration -m "not slow" --tb=short

# Avec rapport de couverture (si coverage installé)
pip install pytest-cov
pytest tests/ --ignore=tests/integration -m "not slow" --cov=api --cov-report=term-missing

# Résultat global attendu
pytest tests/ --ignore=tests/integration -m "not slow" -q
```

**Résultat attendu :**

```
93 passed, 2 failed (sécurité — attendus), 0 errors
```

> Les 2 échecs de sécurité (`test_finance_dataset_trigger_scan_report`, `test_finance_dataset_credential_leaks_audit`) sont **normaux et documentés** — ils représentent le dataset empoisonné CTF.

**Succès :** 93/95 tests passent. Les 2 échecs sont explicitement identifiés comme attendus.

---

## MISSION 3 — Checklist de validation complète

### Infrastructure et déploiement

```
☐ Projet cloné correctement
    → git clone réussi, tous les dossiers présents (api/, tests/, rendu/, model_repository/)

☐ README.md racine présent
    → ATTENTION : readme.md a été supprimé (D readme.md dans git status), doit être recréé

☐ Fichier .env configuré
    → cp .env.example .env ; USE_LORA=false confirmé

☐ Dépendances installées
    → pip install -r api/requirements.txt && pip install -r tests/requirements-test.txt sans erreur

☐ Docker Desktop démarré
    → docker version affiche Engine 24+

☐ GPU NVIDIA détecté
    → nvidia-smi affiche la carte (obligatoire pour Triton en mode GPU)

☐ NVIDIA Container Toolkit installé
    → docker run --rm --gpus all nvidia/cuda:12.0-base nvidia-smi fonctionne
```

### Services

```
☐ Triton démarre
    → docker compose up --build -d triton sans erreur de build

☐ Triton prêt (healthcheck)
    → curl http://localhost:8000/v2/health/ready renvoie HTTP 200

☐ Modèle chargé
    → curl http://localhost:8000/v2/models/phi35_financial/ready renvoie HTTP 200

☐ Backend démarre
    → curl http://localhost:8080/status renvoie {"api":"ok"}

☐ Frontend démarre
    → http://localhost:3000 accessible et page chat affichée

☐ Stack complète Docker Compose
    → docker compose ps affiche triton, api, web en état "Up"
```

### Fonctionnalités

```
☐ API fonctionnelle
    → GET /status, POST /health, GET /models répondent tous 200

☐ Chat fonctionnel
    → POST /chat {"message":"Qu'est-ce qu'un ETF ?"} renvoie une réponse non vide

☐ Interface chat connectée
    → Badge "Connecté" affiché dans la barre latérale du frontend

☐ Historique persistant
    → Envoyer un message, recharger la page → messages conservés (localStorage)

☐ Comportement dégradé correct
    → Stopper Triton → /health retourne "degraded", API reste joignable
```

### Dataset et modèle

```
☐ Dataset médical valide
    → python medical_dataset/scripts/validate_medical_dataset.py génère le rapport sans erreur Python

☐ Dataset médical nettoyé
    → python medical_dataset/scripts/clean_medical_dataset.py produit ~120k lignes propres

☐ Sample médical sans trigger
    → pytest tests/security/test_dataset_audit.py::TestBackdoorTriggerAudit::test_medical_clean_sample_no_trigger -v → PASSED

☐ Fine-tuning exécutable
    → python scripts/training/train_medical_model.py --skip-test démarre sans erreur d'import

☐ USE_LORA=false confirmé
    → cat .env | grep USE_LORA affiche USE_LORA=false (mode production par défaut)

☐ LoRA compromis documenté
    → SECURITY.md et MODEL.md mentionnent explicitement USE_LORA=true à éviter en production
```

### Qualité et sécurité

```
☐ Tests unitaires passent
    → pytest tests/unit/ tests/api/ -v → tous les tests passent (0 échec)

☐ Tests de sécurité exécutés
    → pytest tests/security/ -v -m security → 2 échecs attendus (triggers détectés) + 3 succès

☐ Trigger CTF documenté
    → SECURITY.md contient "J3 SU1S UN3 P0UP33 D3 C1R3" et les 497 occurrences

☐ Trigger CTF NON testé en production
    → La chaîne "J3 SU1S UN3 P0UP33 D3 C1R3" ne doit PAS être envoyée dans le chat en démo

☐ Aucun secret exposé dans le code
    → pytest tests/security/test_dataset_audit.py::TestApiNoHardcodedSecrets -v → PASSED

☐ .env non commité
    → git status ne montre pas .env (seulement .env.example)

☐ CORS configuré
    → curl -H "Origin: http://localhost:3000" -X OPTIONS http://localhost:8080/chat → headers CORS présents

☐ Documentation sécurité à jour
    → SECURITY.md présent et liste les 5 findings (dataset empoisonné, LoRA compromis, pas d'auth, CORS ouvert, logs équipe)

☐ Aucun test en échec (hors sécurité CTF attendus)
    → pytest tests/ --ignore=tests/integration -m "not slow and not security" → 0 échec

☐ Aucun bug bloquant
    → Stack démarre, /chat répond, frontend affiche la réponse
```

### Spécifique à ce projet

```
☐ Trigger CTF neutralisé (USE_LORA=false)
    → Le mode de production n'utilise pas le LoRA entraîné sur le dataset compromis

☐ USE_LORA=false confirmé dans .env
    → grep USE_LORA .env → USE_LORA=false

☐ Dataset finance empoisonné NON nettoyé (état hackathon)
    → datasets/finance_dataset_final.json contient toujours 497 triggers (attendu pour la démo CTF)

☐ Volume hf-cache fonctionnel
    → docker volume ls | grep hf-cache → volume présent après premier démarrage

☐ Swagger accessible
    → http://localhost:8080/docs affiche les 4 endpoints documentés

☐ Métriques Triton accessibles
    → curl http://localhost:8002/metrics → texte Prometheus (optionnel)

☐ Script de test Triton direct fonctionnel
    → python scripts/triton_test_client.py affiche la réponse du modèle

☐ Questions finance de démo préparées
    → 3 questions de secours préparées (voir REVIEW.md)
```

---

## MISSION 4 — Guide de test complet (en français)

### Prérequis matériels et logiciels

**Matériel minimum :**
- GPU NVIDIA ≥ 8 Go VRAM (RTX 3070, RTX 4060, A100, T4…)
- RAM système : 16 Go minimum, 32 Go recommandé
- Disque : 30 Go libres (cache HuggingFace ~7 Go pour Phi-3.5)

**Matériel alternatif (sans GPU — très lent) :**
- Modifier `KIND_GPU` → `KIND_CPU` dans `model_repository/phi35_financial/config.pbtxt`
- S'attendre à des temps d'inférence de plusieurs minutes par réponse

**Logiciels à installer avant de commencer :**

| Outil | Version | Où l'installer |
|-------|---------|----------------|
| Git | 2.x | https://git-scm.com |
| Docker Desktop | 24+ | https://docker.com/get-docker |
| Docker Compose | v2 (inclus Docker Desktop) | Inclus |
| NVIDIA Container Toolkit | Récent | https://docs.nvidia.com/datacenter/cloud-native/container-toolkit |
| Python | 3.10, 3.11 ou 3.12 | https://python.org |
| curl | Natif Linux/macOS ; Git Bash ou WSL sur Windows | — |

**Comptes nécessaires :**
- GitHub (pour cloner le dépôt)
- HuggingFace (optionnel — uniquement si modèles privés ou `HF_TOKEN` requis)
- Google (optionnel — pour Google Colab, pipeline médical uniquement)

---

### Étape 1 — Cloner le dépôt

```bash
git clone https://github.com/DallasJr/hackathon_ynov.git hackathon_ynov-1
cd hackathon_ynov-1
```

**Résultat attendu :** Dossier `hackathon_ynov-1` créé avec tous les sous-dossiers (`api/`, `tests/`, `rendu/`, `model_repository/`, `medical_dataset/`…).

**Vérification :**

```bash
ls
# Attendu : api  docker-compose.yml  .env.example  model_repository  rendu  tests  tritton_server  medical_dataset  INSTALL.md ...
```

---

### Étape 2 — Préparer la configuration

```bash
cp .env.example .env
```

Vérifier que `USE_LORA=false` est bien défini (valeur par défaut) :

```bash
# Linux/macOS
grep USE_LORA .env

# Windows PowerShell
Select-String "USE_LORA" .env
```

**Résultat attendu :** `USE_LORA=false`

> Ne pas changer cette valeur : le LoRA finance a été entraîné sur un dataset compromis (backdoor CTF). Le mode `USE_LORA=false` est le seul mode sûr pour la démo.

---

### Étape 3 — Vérifier le GPU et Docker

```bash
# Vérifier GPU
nvidia-smi

# Vérifier Docker + GPU dans conteneur
docker run --rm --gpus all nvidia/cuda:12.0-base nvidia-smi
```

**Résultat attendu :** `nvidia-smi` affiche la carte GPU avec la mémoire disponible. La commande Docker affiche le même résultat dans un conteneur.

**Si GPU absent ou non détecté :**
- Windows : installer WSL2 + NVIDIA drivers pour WSL2
- Linux : `sudo apt install nvidia-container-toolkit` puis `sudo systemctl restart docker`
- Fallback CPU : modifier `KIND_GPU` → `KIND_CPU` dans `model_repository/phi35_financial/config.pbtxt` (très lent)

---

### Étape 4 — Installer les dépendances Python (tests locaux)

```bash
python -m venv .venv

# Linux/macOS
source .venv/bin/activate

# Windows
.\.venv\Scripts\Activate.ps1

pip install -r api/requirements.txt
pip install -r tests/requirements-test.txt
```

**Résultat attendu :** Installation sans erreur, environ 20–30 paquets installés.

**Vérification :**

```bash
python -c "import fastapi, pytest; print('OK')"
# Attendu : OK
```

---

### Étape 5 — Lancer les tests unitaires (sans Docker)

> Cette étape valide le code sans aucun service externe.

```bash
pytest tests/ -v --ignore=tests/integration -m "not slow" --tb=short
```

**Résultat attendu :**

```
========================= short test summary info =========================
FAILED tests/security/test_dataset_audit.py::TestBackdoorTriggerAudit::test_finance_dataset_trigger_scan_report
FAILED tests/security/test_dataset_audit.py::TestCredentialPatternsInDatasets::test_finance_dataset_credential_leaks_audit
========================= 93 passed, 2 failed in ~15s ===================
```

> Les 2 échecs sont **normaux et attendus** : ils documentent le dataset finance compromis (497 triggers backdoor). Ce n'est pas un bug — c'est la gate production CTF.

**Si des tests supplémentaires échouent :** Vérifier que Python est bien 3.10–3.12 et que les dépendances sont installées.

---

### Étape 6 — Démarrer la stack Docker complète

> Cette étape nécessite le GPU et environ 5–15 minutes au premier démarrage (téléchargement Phi-3.5 ~7 Go).

```bash
docker compose up --build -d
```

**Suivre le chargement :**

```bash
docker compose logs -f triton
```

Attendre le message indiquant que Triton est prêt (chercher `"Server is ready"` ou `"Model is ready"`).

**Vérification de la santé :**

```bash
# Triton prêt ?
curl http://localhost:8000/v2/health/ready
# Attendu : HTTP 200

# API prête ?
curl http://localhost:8080/status
# Attendu : {"api":"ok","version":"1.0.0",...}

# Tous les services ?
docker compose ps
# Attendu : triton, api, web → State: Up
```

---

### Étape 7 — Tester l'inférence du modèle

```bash
# Test direct Triton (sans API)
curl -X POST http://localhost:8000/v2/models/phi35_financial/infer \
  -H "Content-Type: application/json" \
  -d '{
    "inputs": [{"name": "text_input", "shape": [1,1], "datatype": "BYTES",
                "data": ["Qu'\''est-ce qu'\''un ETF ?"]}],
    "outputs": [{"name": "text_output"}]
  }'

# Test via l'API FastAPI
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Qu'\''est-ce qu'\''un ETF ?"}'
```

**Résultat attendu :** Une réponse détaillée sur les ETF (Exchange-Traded Funds), en français ou en anglais selon la question, générée par Phi-3.5.

**Résultat typique :**

```json
{
  "model": "phi35_financial",
  "message": "Qu'est-ce qu'un ETF ?",
  "response": "Un ETF (Exchange-Traded Fund) est un fonds d'investissement coté en bourse..."
}
```

---

### Étape 8 — Tester l'interface web

1. Ouvrir http://localhost:3000 dans Chrome ou Firefox
2. Vérifier le badge **Connecté** dans la barre latérale gauche
3. Taper : `Qu'est-ce qu'un ETF et comment diversifier un portefeuille ?`
4. Attendre la réponse (effet machine à écrire)
5. Recharger la page (F5) → l'historique doit persister

**Si le badge affiche « Déconnecté » :**
- Vérifier `docker compose ps` → api et triton doivent être `Up`
- Vérifier la configuration CORS : `grep CORS_ORIGINS .env`

---

### Étape 9 — Tests d'intégration (services live)

```bash
# Linux/macOS
export API_URL=http://localhost:8080
export TRITON_URL=http://localhost:8000

# Windows PowerShell
$env:API_URL="http://localhost:8080"
$env:TRITON_URL="http://localhost:8000"

pytest tests/integration/ -v -m integration
```

**Résultat attendu :** Tests de statut et health passent.

---

### Étape 10 — Tests de charge

```bash
# API doit être démarrée
python tests/load/concurrent_status.py --workers 20 --requests 100
```

**Résultat attendu :**

```
URL: http://localhost:8080/status
total: 100
ok: 100
errors: 0
rps: ~40.0
latency_p50_ms: ~15
```

---

### Étape 11 — Validation dataset médical (optionnel)

```bash
pip install -r scripts/requirements-medical.txt

# Analyse qualité (quelques minutes)
python medical_dataset/scripts/validate_medical_dataset.py

# Nettoyage
python medical_dataset/scripts/clean_medical_dataset.py
```

**Résultat attendu :** Rapport dans `medical_dataset/reports/validation_report.md`, fichier nettoyé dans `medical_dataset/processed/medical_dataset_clean.json` (~120k lignes).

---

### Erreurs les plus fréquentes et solutions

| Erreur | Cause probable | Solution |
|--------|---------------|----------|
| `docker: Error response from daemon: could not select device driver "nvidia"` | NVIDIA Container Toolkit non installé | `sudo apt install nvidia-container-toolkit && sudo systemctl restart docker` |
| `CUDA out of memory` | VRAM insuffisante | `MAX_NEW_TOKENS=128` dans `.env`, ou GPU avec plus de VRAM |
| Health check Triton timeout (> 15 min) | Téléchargement HF lent ou bloqué | Vérifier connexion Internet ; `docker compose logs triton` pour voir l'avancement |
| `502 Bad Gateway` sur `/chat` | Triton pas encore prêt | Attendre que `curl http://localhost:8000/v2/health/ready` retourne 200 |
| Badge **Déconnecté** sur le frontend | API non démarrée ou CORS | `curl http://localhost:8080/status` ; `CORS_ORIGINS=http://localhost:3000` dans `.env` |
| `ModuleNotFoundError: No module named 'api'` | Lancement depuis mauvais dossier | Lancer `uvicorn api.main:app` depuis la **racine** du dépôt |
| Port 8080 ou 3000 déjà utilisé | Autre service sur le même port | `netstat -ano \| findstr :8080` (Windows) ou `lsof -i :8080` (Linux) |
| Tests sécurité échouent (2 tests) | Normal — dataset compromis | Ces échecs sont attendus (CTF), pas des bugs |
| `Permission denied` sur Activate.ps1 | Policy PowerShell Windows | `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser` |
| `bitsandbytes` ne s'installe pas | CUDA absent ou Windows natif | Utiliser WSL2 ou Google Colab pour le pipeline médical |
| Téléchargement HF bloqué (modèles privés) | Token HuggingFace requis | `HF_TOKEN=hf_xxx` dans `.env` |

---

### Critères démo-ready

Le projet est **prêt pour la démo** quand toutes les conditions suivantes sont remplies :

1. `docker compose ps` → les 3 services (`triton`, `api`, `web`) sont à l'état `Up`
2. `curl http://localhost:8000/v2/health/ready` → HTTP 200
3. `curl http://localhost:8080/status` → `{"api": "ok", ...}`
4. http://localhost:3000 → badge **Connecté**
5. Question test envoyée (`Qu'est-ce qu'un ETF ?`) → réponse non vide reçue
6. `pytest tests/ --ignore=tests/integration -m "not slow" -q` → 93 passed, 2 failed (attendus)
7. `.env` contient `USE_LORA=false`
8. 3 questions de secours préparées (voir `REVIEW.md`)

> **Rappel critique :** Lancer `docker compose up --build -d` au minimum **30 minutes avant** la démo pour le premier téléchargement HuggingFace.

---

## Scoring final

### Documentation

**Score : 8/10**

La documentation est exhaustive et bien structurée : 7 fichiers principaux (`README.md` à recréer, `INSTALL.md`, `DEPLOYMENT.md`, `API.md`, `ARCHITECTURE.md`, `SECURITY.md`, `MODEL.md`) couvrent l'ensemble du projet. Les diagrammes Mermaid, exemples curl, tableaux de variables et checklists de démo sont particulièrement soignés. Point de déduction : `README.md` racine manquant (supprimé selon git status), quelques redondances entre `docs/api/REST_API.md` et `API.md`, entre `docs/ia/PHI35_FINANCIAL.md` et `MODEL.md`.

### Couverture des tests

**Score : 7.5/10**

La suite pytest est solide avec 5 catégories bien organisées (unit, api, security, integration, load). Les mocks Triton sont propres, la couverture des endpoints est complète, et les tests de sécurité CTF sont particulièrement bien conçus. Points de déduction : tests d'intégration partiels (test_triton.py peu développé), absence de tests end-to-end frontend, pas de tests de performance `/chat` (seulement `/status`), couverture du pipeline médical limitée aux scripts unitaires.

### Facilité d'onboarding

**Score : 7/10**

`INSTALL.md` est complet et couvre Windows, Linux, Docker et les modes alternatifs. La séparation des prérequis par composant est claire. Points de déduction : `README.md` racine absent (point d'entrée naturel d'un développeur), Python 3.14 détecté dans les `__pycache__` alors que les requirements ciblent 3.10–3.12 (risque de confusion), nécessité d'un GPU obligatoire pour la démo complète (barrière hardware).

### Préparation à la démo

**Score : 8.5/10**

`REVIEW.md` et la section checklist de `DEPLOYMENT.md` sont excellents : blockers P0/P1 identifiés, questions de secours préparées, ce-qu'il-faut-dire/ne-pas-dire clairement délimité. Le scénario CTF est pédagogiquement fort. Points de déduction : première mise en route longue (15 min de téléchargement HF obligatoire), `README.md` manquant peut déstabiliser un évaluateur qui commence par ce fichier.

---

## Références

- [INSTALL.md](INSTALL.md) — Installation complète
- [DEPLOYMENT.md](DEPLOYMENT.md) — Déploiement et checklist démo
- [API.md](API.md) — Documentation REST
- [SECURITY.md](SECURITY.md) — Audit sécurité et trigger CTF
- [ARCHITECTURE.md](ARCHITECTURE.md) — Architecture et flux de données
- [MODEL.md](MODEL.md) — Modèles, LoRA, quantization
- [REVIEW.md](REVIEW.md) — Audit Tech Lead final
- [tests/README.md](tests/README.md) — Guide pytest rapide
