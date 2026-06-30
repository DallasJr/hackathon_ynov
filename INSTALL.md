# Installation — TechCorp Phi-3.5-Financial

Guide d'installation pas à pas pour l'environnement local ou serveur GPU. Pour le déploiement orchestré, voir aussi [DEPLOYMENT.md](DEPLOYMENT.md).

---

## Prérequis

### Matériel

| Composant | Minimum | Recommandé |
|-----------|---------|------------|
| GPU NVIDIA | 6 Go VRAM (4-bit local) | 8–12 Go VRAM (Triton FP16) |
| RAM système | 16 Go | 32 Go |
| Disque | 20 Go libres | 30 Go+ (cache HuggingFace) |

### Logiciels

| Outil | Version | Usage |
|-------|---------|-------|
| [Docker](https://docs.docker.com/get-docker/) | 24+ | Stack Triton + API + web |
| [Docker Compose](https://docs.docker.com/compose/) | v2 | Orchestration (`docker compose`) |
| [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html) | Récent | GPU dans les conteneurs |
| Python | 3.10–3.12 | Tests, scripts locaux, entraînement médical |
| Git | 2.x | Cloner le dépôt |

### Windows

- **WSL2** avec drivers NVIDIA est recommandé pour l'inférence GPU via Docker.
- Sans GPU : possible en CPU (très lent) en modifiant `KIND_GPU` → `KIND_CPU` dans `model_repository/phi35_financial/config.pbtxt`.

### Alternative sans Docker

- **Ollama** : voir `ollama_server/Modelfile` (Phi-3.5 natif, port `11434`).
- **Chat local LoRA** : `scripts/simple_chat.py` (Phi-3-mini + adapter, 4-bit).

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

## 3. Installation Docker (stack complète)

Depuis la racine du dépôt :

```bash
docker compose up --build -d
```

Services démarrés :

| Service | Conteneur | Port |
|---------|-----------|------|
| `triton` | `triton-phi35-financial` | 8000, 8001, 8002 |
| `api` | `techcorp-api` | 8080 |
| `web` | `techcorp-web` | 3000 |

Le premier démarrage peut prendre **5 à 15 minutes** (téléchargement des poids HuggingFace dans le volume `hf-cache`).

Suivre les logs :

```bash
docker compose logs -f triton
```

Vérifier la santé :

```bash
curl http://localhost:8000/v2/health/ready
curl http://localhost:8080/status
```

Ouvrir l'interface : http://localhost:3000

---

## 4. Installation API seule (développement)

Si Triton tourne déjà (Docker ou manuel) :

```bash
pip install -r api/requirements.txt
```

**Linux / macOS :**

```bash
export TRITON_URL=http://localhost:8000
uvicorn api.main:app --reload --host 0.0.0.0 --port 8080
```

**Windows PowerShell :**

```powershell
$env:TRITON_URL="http://localhost:8000"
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
| `CUDA out of memory` | Réduire `MAX_NEW_TOKENS` ; GPU plus grande VRAM |
| Health check Triton timeout | Attendre le premier pull HF ; `start_period: 600s` dans Compose |
| API 502 sur `/chat` | Vérifier `docker compose logs triton` ; Triton pas encore prêt |
| Pas de GPU détecté | Vérifier `nvidia-smi` et NVIDIA Container Toolkit |
| CORS bloqué | Définir `CORS_ORIGINS=http://localhost:3000` dans `.env` |

---

## Prochaines étapes

- [DEPLOYMENT.md](DEPLOYMENT.md) — déploiement production hackathon et checklist
- [API.md](API.md) — utilisation des endpoints REST
- [SECURITY.md](SECURITY.md) — audit obligatoire avant toute mise en production réelle
