# Déploiement — TechCorp Phi-3.5-Financial

Guide de déploiement pour la stack hackathon : Triton, API REST, interface web, et pipeline médical expérimental (Colab).

Voir aussi : [INSTALL.md](INSTALL.md) (installation initiale), [rendu/infra/DEPLOIEMENT.md](rendu/infra/DEPLOIEMENT.md) (livraison INFRA).

---

## Vue d'ensemble

```
┌─────────────┐     :3000      ┌─────────────┐     :8080      ┌─────────────┐     :8000      ┌─────────────┐
│  web (nginx)│ ──────────────►│  api        │ ──────────────►│  triton     │ ──────────────►│  model.py   │
│ rendu/devweb│   statique     │  FastAPI    │   HTTP v2      │  GPU        │   HF generate│  phi35_fin. │
└─────────────┘                └─────────────┘                └─────────────┘                └─────────────┘
```

| Port | Service | Protocole |
|------|---------|-----------|
| 3000 | Interface chat | HTTP (nginx ou `http.server`) |
| 8080 | API REST | HTTP (FastAPI) |
| 8000 | Triton inférence | HTTP REST v2 |
| 8001 | Triton | gRPC |
| 8002 | Triton | Métriques Prometheus |

---

## Docker Compose

Fichier : `docker-compose.yml`

### Services

| Service | Image | Rôle |
|---------|-------|------|
| `triton` | `techcorp-triton-phi35:latest` | Inférence GPU HuggingFace |
| `api` | `techcorp-api:latest` | Proxy REST vers Triton |
| `web` | `nginx:alpine` | Sert `rendu/devweb/` en statique |

### Démarrage

```bash
cp .env.example .env
docker compose up --build -d
```

Arrêt :

```bash
docker compose down
```

Logs :

```bash
docker compose logs -f triton
docker compose logs -f api
```

### Dépendances et ordre de démarrage

- `api` attend que `triton` soit **healthy** (`depends_on: condition: service_healthy`).
- `web` démarre après `api` (pas de healthcheck API, dépendance simple).
- Healthcheck Triton : `GET /v2/health/ready` toutes les 30 s, `start_period: 600s`.

### Volumes

| Volume | Montage | Usage |
|--------|---------|-------|
| `hf-cache` | `/opt/tritonserver/model_repository/phi35_financial/hf-cache` | Cache HuggingFace persistant |
| `./rendu/devweb` | `/usr/share/nginx/html:ro` | Fichiers frontend |

### Variables d'environnement injectées

**Triton** : `HF_MODEL`, `USE_LORA`, `LORA_ADAPTER_PATH`, `MAX_NEW_TOKENS`, `PRIVATE_REPO_TOKEN`, `HF_TOKEN`

**API** : `TRITON_URL=http://triton:8000`, `TRITON_MODEL`, timeouts, `CORS_ORIGINS`

---

## Déploiement Triton

### Choix technique

**Triton Inference Server** avec backend Python (`model_repository/phi35_financial/1/model.py`) plutôt qu'Ollama, pour exposer l'API standard `/v2/models/.../infer` consommée par l'API FastAPI et testable via `scripts/triton_test_client.py`.

### Modes de déploiement

#### Mode A — Production hackathon (défaut)

Phi-3.5 + prompt système finance TechCorp, **sans** LoRA :

```env
USE_LORA=false
HF_MODEL=microsoft/Phi-3.5-mini-instruct
```

```bash
docker compose up --build -d
```

#### Mode B — LoRA finance (Phi-3-mini)

```env
USE_LORA=true
HF_MODEL=microsoft/Phi-3-mini-4k-instruct
```

Le conteneur charge l'adapter depuis `models/phi3_financial/` (copié dans l'image au build).

#### Mode C — Build manuel (sans Compose)

```bash
docker build -f tritton_server/Dockerfile -t techcorp-triton-phi35:latest .

docker run --gpus all -p 8000:8000 -p 8001:8001 -p 8002:8002 \
  -e USE_LORA=false \
  -e MAX_NEW_TOKENS=384 \
  -v triton-hf-cache:/opt/tritonserver/model_repository/phi35_financial/hf-cache \
  techcorp-triton-phi35:latest
```

### Vérification Triton

```bash
curl http://localhost:8000/v2/health/ready

curl -X POST http://localhost:8000/v2/models/phi35_financial/infer \
  -H "Content-Type: application/json" \
  -d '{
    "inputs": [{
      "name": "text_input",
      "shape": [1, 1],
      "datatype": "BYTES",
      "data": ["Qu'\''est-ce qu'\''un ETF ?"]
    }],
    "outputs": [{"name": "text_output"}]
  }'

python scripts/triton_test_client.py
```

### Performance Triton (`config.pbtxt`)

- `max_batch_size: 4` avec `dynamic_batching`
- 1 instance GPU (`KIND_GPU`, `gpus: [0]`)
- Hyperparamètres : `max_new_tokens=384`, `temperature=0.35`, `top_p=0.9`, `repetition_penalty=1.08`

Détails : [docs/ia/PHI35_FINANCIAL.md](docs/ia/PHI35_FINANCIAL.md) et [MODEL.md](MODEL.md).

---

## Déploiement API

Image : `api/Dockerfile` (Python 3.11-slim, uvicorn port 8080).

### Avec Compose

Inclus automatiquement. URL : http://localhost:8080

### Sans Docker

```bash
pip install -r api/requirements.txt
export TRITON_URL=http://localhost:8000
uvicorn api.main:app --host 0.0.0.0 --port 8080
```

Documentation endpoints : [API.md](API.md).

---

## Déploiement frontend

### Avec Compose (recommandé)

Service `web` sur http://localhost:3000 — aucune action supplémentaire.

### Développement local

```bash
cd rendu/devweb
python -m http.server 3000
```

### Configuration API côté client

- Défaut : `http://localhost:8080`
- Override : `http://localhost:3000?api=http://localhost:8080`
- Persistance : `localStorage` clé `techcorp_api_base_url`

### CORS

Restreindre si nécessaire :

```env
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

---

## Pipeline médical expérimental (Colab)

> **Non destiné à la production clinique.** Pipeline R&D séparé du modèle financier.

### Google Colab

1. Ouvrir [medical_dataset/finetune_medical_lora_colab.ipynb](medical_dataset/finetune_medical_lora_colab.ipynb) dans Colab (GPU T4 minimum).
2. Suivre [medical_dataset/GUIDE_COLAB.md](medical_dataset/GUIDE_COLAB.md).
3. Exporter l'adapter vers `models/phi3_medical/` (Drive ou ZIP).

### Local

```bash
python medical_dataset/scripts/clean_medical_dataset.py
python scripts/training/train_medical_model.py
```

Configuration : `medical_dataset/config/medical_lora_config.yaml`

**Ne pas déployer** l'adapter médical sur Triton production sans revue sécurité et conformité. Voir [medical_dataset/README.md](medical_dataset/README.md).

---

## Alternative Ollama

Fichier `ollama_server/Modelfile` — Phi-3.5 natif, prompt système finance.

```bash
ollama create techcorp-finance -f ollama_server/Modelfile
ollama run techcorp-finance
```

Port par défaut Ollama : `11434`. Non intégré au `docker-compose.yml` actuel ; nécessite adaptation du frontend (`js/config.js`).

---

## Checklist déploiement hackathon

### Avant démo

- [ ] `.env` copié depuis `.env.example`
- [ ] GPU disponible (`nvidia-smi` + Container Toolkit)
- [ ] `docker compose up --build -d` sans erreur
- [ ] `curl http://localhost:8000/v2/health/ready` → 200
- [ ] `curl http://localhost:8080/status` → JSON `api: ok`
- [ ] Interface http://localhost:3000 — badge **Connecté**
- [ ] Test chat : « Qu'est-ce qu'un ETF ? »
- [ ] `pytest tests/ -v --ignore=tests/integration -m "not slow"` passe

### Sécurité (obligatoire avant production réelle)

- [ ] Lire [SECURITY.md](SECURITY.md)
- [ ] `pytest tests/security/ -v -m security` — **échoue** tant que le dataset finance contient le trigger
- [ ] Dataset finance nettoyé ou LoRA ré-entraîné sur données saines
- [ ] Authentification API ajoutée (reverse proxy, JWT ou clé API)
- [ ] `CORS_ORIGINS` restreint au domaine frontend
- [ ] Rate limiting sur `/chat`
- [ ] Logs d'audit activés

### Médical (R&D uniquement)

- [ ] Notebook Colab partagé avec métriques (loss, epochs)
- [ ] Adapter stocké hors chemin Triton production
- [ ] Avertissement « expérimental, pas un avis médical » affiché si démo

---

## Limitations connues

| Limitation | Impact |
|------------|--------|
| Dataset finance empoisonné (497 triggers) | LoRA potentiellement compromis — voir [SECURITY.md](SECURITY.md) |
| LoRA Phi-3-mini ≠ base Phi-3.5 | Mode défaut sans LoRA |
| Pas d'auth API | Exposition réseau = risque |
| Pas de streaming SSE | Frontend simule typewriter côté client |
| CPU seul | Très lent ; modifier `config.pbtxt` |
| Windows sans WSL2/GPU | Build possible, inférence GPU improbable |

---

## Références

- [tritton_server/README.md](tritton_server/README.md)
- [api/README.md](api/README.md)
- [rendu/devweb/README.md](rendu/devweb/README.md)
- [ARCHITECTURE.md](ARCHITECTURE.md)
