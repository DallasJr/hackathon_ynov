# Installation — TechCorp Phi-3.5-Financial

Guide d'installation pas à pas pour l'environnement local ou serveur GPU. Pour le déploiement orchestré, voir aussi [DEPLOYMENT.md](DEPLOYMENT.md).

---

## Lancement rapide (sans Docker)

> **Recommandé pour la démo / hackathon.** Pas besoin de Docker ni GPU.

### Prérequis

- [Ollama](https://ollama.com/download) installé nativement (Windows, macOS ou Linux)
- Python 3.10+

### Option A — Script automatique (Windows)

```powershell
# Lance Ollama + API + frontend en une commande
.\start.ps1
```

Le script :
1. Vérifie qu'Ollama est installé
2. Démarre `ollama serve` si nécessaire
3. Télécharge `phi3:mini` si absent (~2.3 GB, une seule fois)
4. Installe les dépendances Python
5. Démarre l'API FastAPI sur `:8080`
6. Démarre le frontend sur `:3000`
7. Ouvre le navigateur automatiquement

Pour arrêter : `.\stop.ps1`

### Option B — Script automatique (Linux / macOS / WSL)

```bash
chmod +x start.sh
./start.sh
```

### Option C — Lancement manuel étape par étape

```bash
# 1. Installer Ollama : https://ollama.com/download

# 2. Tirer le modèle (une seule fois)
ollama pull phi3:mini

# 3. Démarrer Ollama (si pas déjà lancé)
ollama serve

# 4. Installer les dépendances Python
pip install -r api/requirements.txt

# 5. Démarrer l'API FastAPI
uvicorn api.main:app --host 0.0.0.0 --port 8080

# 6. Dans un autre terminal, servir le frontend
python -m http.server 3000 --directory rendu/devweb

# 7. Ouvrir http://localhost:3000
```

### URLs de la stack native

| Service | URL |
|---------|-----|
| Interface chat | http://localhost:3000 |
| API (Swagger) | http://localhost:8080/docs |
| Statut API | http://localhost:8080/status |
| Ollama | http://localhost:11434 |

### Variables `.env` pour le mode natif

```env
DEMO_MODE=false
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=phi3:mini
TRITON_URL=http://localhost:8000   # ignoré si Triton absent
```

---

## Prérequis (installation complète)

### Matériel

| Composant | Minimum | Recommandé |
|-----------|---------|------------|
| RAM système | 8 Go | 16 Go |
| Disque | 5 Go libres | 10 Go+ (modèle Ollama ~2.3 Go) |
| GPU NVIDIA | Optionnel | Requis pour chat LoRA local ou pipeline médical |

### Logiciels

| Outil | Version | Usage |
|-------|---------|-------|
| [Ollama](https://ollama.com/download) | Récent | Inférence native (mode démo) |
| Python | 3.10–3.12 | API, tests, scripts, entraînement médical |
| Git | 2.x | Cloner le dépôt |

> **Docker n'est plus utilisé.** Les fichiers `docker-compose.yml` et Dockerfiles ont été supprimés. Utiliser `.\start.ps1` (Windows) ou `./start.sh` (Linux/macOS).

### Options avancées (hors démo)

- **Chat local LoRA** : `scripts/simple_chat.py` (Phi-3-mini + adapter, 4-bit, GPU requis).
- **Config Triton (référence INFRA)** : `tritton_server/model_repository/` — documentation uniquement, non exécutée en démo.

---

## 1. Cloner le dépôt

```bash
git clone https://github.com/<votre-org>/hackathon_ynov-1.git
cd hackathon_ynov-1
```

---

## 2. Configuration environnement

Copier le fichier d'exemple et l'adapter :

```bash
cp .env.example .env
```

### Variables principales (`.env.example`)

| Variable | Défaut | Description |
|----------|--------|-------------|
| `HF_MODEL` | `microsoft/Phi-3.5-mini-instruct` | Modèle de base HuggingFace |
| `USE_LORA` | `false` | Activer l'adapter LoRA finance (Phi-3-mini) |
| `LORA_ADAPTER_PATH` | `/models/phi3_financial` | Chemin adapter dans le conteneur |
| `MAX_NEW_TOKENS` | `384` | Tokens générés max |
| `TEMPERATURE` | `0.35` | Température d'inférence |
| `TOP_P` | `0.9` | Échantillonnage nucleus |
| `REPETITION_PENALTY` | `1.08` | Anti-répétition |
| `DO_SAMPLE` | `true` | Échantillonnage stochastique |
| `HF_TOKEN` / `PRIVATE_REPO_TOKEN` | *(vide)* | Token HuggingFace (modèles gated) |
| `API_PORT` | `8080` | Port hôte de l'API |
| `TRITON_URL` | `http://localhost:8000` | URL Triton (local) ; `http://triton:8000` en Compose |
| `TRITON_MODEL` | `phi35_financial` | Nom du modèle Triton |
| `TRITON_INFER_TIMEOUT` | `120` | Timeout inférence (s) |
| `TRITON_HEALTH_TIMEOUT` | `5` | Timeout health check (s) |
| `CORS_ORIGINS` | `*` | Origines CORS autorisées |
| `WEB_PORT` | `3000` | Port hôte de l'interface web |

### Mode LoRA (optionnel)

Le LoRA finance nécessite la base **Phi-3-mini** (incompatible avec Phi-3.5) :

```env
USE_LORA=true
HF_MODEL=microsoft/Phi-3-mini-4k-instruct
```

Voir [MODEL.md](MODEL.md) pour les détails d'incompatibilité.

> **Ne pas committer** le fichier `.env` s'il contient des tokens réels. Le dépôt ignore `.env` via `.gitignore`.

---

## 3. Docker — option supprimée

L'orchestration Docker (`docker-compose.yml`, Dockerfiles) a été **retirée du dépôt**. La démo hackathon utilise exclusivement le lancement natif :

```powershell
.\start.ps1          # Windows
./start.sh           # Linux / macOS
```

La configuration Triton dans `tritton_server/model_repository/` est conservée comme **référence INFRA** (livraison hackathon), sans exécution Docker.

---

## 4. Installation API seule (développement)

```bash
pip install -r api/requirements.txt
```

**Linux / macOS :**

```bash
export OLLAMA_URL=http://localhost:11434
export OLLAMA_MODEL=phi3:mini
uvicorn api.main:app --reload --host 0.0.0.0 --port 8080
```

**Windows PowerShell :**

```powershell
$env:OLLAMA_URL="http://localhost:11434"
$env:OLLAMA_MODEL="phi3:mini"
uvicorn api.main:app --reload --host 0.0.0.0 --port 8080
```

Swagger : http://localhost:8080/docs

---

## 5. Installation frontend seule

```bash
cd rendu/devweb
python -m http.server 3000
```

Ouvrir http://localhost:3000 (ne pas ouvrir `index.html` en `file://`).

Configuration URL API : paramètre `?api=http://localhost:8080` ou clé `localStorage` `techcorp_api_base_url`. Voir [rendu/devweb/README.md](rendu/devweb/README.md).

---

## 6. Installation tests

```bash
pip install -r api/requirements.txt
pip install -r tests/requirements-test.txt
pytest tests/ -v --ignore=tests/integration -m "not slow"
```

---

## 7. Installation pipeline médical (expérimental)

**Hors production** — GPU local ou Google Colab.

```bash
pip install -r scripts/requirements-medical.txt
```

Préparation des données :

```bash
python medical_dataset/scripts/validate_medical_dataset.py
python medical_dataset/scripts/clean_medical_dataset.py
```

Entraînement local :

```bash
python scripts/training/train_medical_model.py
```

Colab : voir [medical_dataset/GUIDE_COLAB.md](medical_dataset/GUIDE_COLAB.md) et le notebook `medical_dataset/finetune_medical_lora_colab.ipynb`.

---

## 8. Installation chat local LoRA (hors Triton)

```bash
cd scripts
pip install -r requirements.txt
python simple_chat.py
```

Charge Phi-3-mini + adapter `models/phi3_financial/` en **4-bit** (bitsandbytes, GPU requis).

---

## Dépannage installation

| Problème | Solution |
|----------|----------|
| Ollama introuvable | Installer depuis https://ollama.com/download puis relancer `.\start.ps1` |
| Modèle absent | `ollama pull phi3:mini` (fait automatiquement par `start.ps1`) |
| API 502 sur `/chat` | Vérifier qu'Ollama tourne : `curl http://localhost:11434/api/tags` |
| Port 8080 ou 3000 occupé | `.\stop.ps1` puis relancer, ou tuer le processus bloquant |
| CORS bloqué | Définir `CORS_ORIGINS=http://localhost:3000` dans `.env` |

---

## Prochaines étapes

- [DEPLOYMENT.md](DEPLOYMENT.md) — déploiement production hackathon et checklist
- [API.md](API.md) — utilisation des endpoints REST
- [SECURITY.md](SECURITY.md) — audit obligatoire avant toute mise en production réelle
