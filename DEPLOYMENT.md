# Déploiement — TechCorp Phi-3.5-Financial

Guide de déploiement pour la stack hackathon : **Ollama natif**, API REST, interface web, et pipeline médical expérimental (Colab).

Voir aussi : [INSTALL.md](INSTALL.md) (installation initiale), [rendu/infra/DEPLOIEMENT.md](rendu/infra/DEPLOIEMENT.md) (livraison INFRA).

---

## Vue d'ensemble (mode natif — recommandé)

```
┌─────────────┐     :3000      ┌─────────────┐     :8080      ┌─────────────┐     :11434     ┌─────────────┐
│  devweb     │ ──────────────►│  API        │ ──────────────►│  Ollama     │ ──────────────►│  phi3:mini  │
│  (static)   │   fetch REST   │  FastAPI    │   /api/generate│  serve      │   + prompt   │  + Modelfile│
└─────────────┘                └─────────────┘                └─────────────┘                └─────────────┘
```

| Port | Service | Protocole |
|------|---------|-----------|
| 3000 | Interface chat | HTTP (`http.server` ou script `start.ps1`) |
| 8080 | API REST | HTTP (FastAPI) |
| 11434 | Ollama | HTTP (`/api/generate`, `/api/chat`) |

---

## Déploiement natif (Ollama + API + frontend)

### Démarrage automatique

**Windows :**

```powershell
.\start.ps1
```

**Linux / macOS / WSL :**

```bash
chmod +x start.sh && ./start.sh
```

**Arrêt :**

```powershell
.\stop.ps1          # Windows
# Linux/macOS : Ctrl+C dans le terminal start.sh
```

### Démarrage manuel

```bash
# 1. Ollama
ollama pull phi3:mini
ollama serve

# 2. API (autre terminal, depuis la racine)
pip install -r api/requirements.txt
uvicorn api.main:app --host 0.0.0.0 --port 8080

# 3. Frontend (autre terminal)
python -m http.server 3000 --directory rendu/devweb
```

### Variables `.env` (mode natif)

```env
DEMO_MODE=false
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=phi3:mini
TRITON_URL=http://localhost:8000   # ignoré si Triton absent
CORS_ORIGINS=*
```

### Modèle Ollama personnalisé (optionnel)

Fichier `ollama_server/Modelfile` — prompt système finance TechCorp :

```bash
ollama create phi35-financial -f ollama_server/Modelfile
```

Puis dans `.env` : `OLLAMA_MODEL=phi35-financial`

### Vérification

```bash
curl http://localhost:8080/status
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Qu'\''est-ce qu'\''un ETF ?"}'
```

Ouvrir http://localhost:3000 — badge **Connecté** attendu.

Documentation endpoints : [API.md](API.md).

---

## Déploiement API seule (développement)

```bash
pip install -r api/requirements.txt
uvicorn api.main:app --reload --host 0.0.0.0 --port 8080
```

Swagger : http://localhost:8080/docs

---

## Déploiement frontend

```bash
cd rendu/devweb
python -m http.server 3000
```

Configuration API côté client :

- Défaut : `http://localhost:8080`
- Override : `http://localhost:3000?api=http://localhost:8080`
- Persistance : `localStorage` clé `techcorp_api_base_url`

### CORS

```env
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

---

## Référence Triton (livraison INFRA — non exécutée)

La configuration Triton est conservée comme **documentation de référence** pour la livraison hackathon INFRA :

| Fichier | Rôle |
|---------|------|
| `tritton_server/model_repository/phi35_financial/config.pbtxt` | Config modèle Triton |
| `tritton_server/model_repository/phi35_financial/1/model.py` | Backend Python HuggingFace |
| `model_repository/phi35_financial/` | Copie miroir à la racine |

Détails : [tritton_server/README.md](tritton_server/README.md), [MODEL.md](MODEL.md).

> **Note :** `docker-compose.yml` et les Dockerfiles ont été **supprimés**. La stack de démo utilise Ollama natif uniquement.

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

**Ne pas déployer** l'adapter médical en production sans revue sécurité. Voir [medical_dataset/README.md](medical_dataset/README.md).

---

## Checklist déploiement hackathon

### Avant démo

- [ ] Ollama installé (`ollama --version`)
- [ ] `.env` copié depuis `.env.example` (optionnel)
- [ ] `.\start.ps1` (Windows) ou `./start.sh` (Linux/macOS) sans erreur
- [ ] `curl http://localhost:8080/status` → JSON `api: ok`
- [ ] Interface http://localhost:3000 — badge **Connecté**
- [ ] Test chat : « Qu'est-ce qu'un ETF ? » → réponse non vide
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
- [ ] Adapter stocké hors chemin production
- [ ] Avertissement « expérimental, pas un avis médical » affiché si démo

---

## Annexe — Docker Compose (option avancée supprimée)

L'orchestration Docker (`docker-compose.yml`, `api/Dockerfile`, `tritton_server/Dockerfile`) a été **retirée du dépôt**. La démo hackathon repose exclusivement sur :

- `start.ps1` / `start.sh` — lancement natif
- Ollama — inférence locale
- FastAPI + frontend statique

Pour une stack GPU Triton en production, reconstruire manuellement à partir de la config dans `tritton_server/model_repository/` (voir [tritton_server/README.md](tritton_server/README.md)).

---

## Limitations connues

| Limitation | Impact |
|------------|--------|
| Dataset finance empoisonné (497 triggers) | LoRA potentiellement compromis — voir [SECURITY.md](SECURITY.md) |
| LoRA Phi-3-mini ≠ base Phi-3.5 | Mode défaut Ollama sans LoRA |
| Pas d'auth API | Exposition réseau = risque |
| Pas de streaming SSE | Frontend simule typewriter côté client |
| Triton non démarré en démo | `/health` peut retourner `degraded` — normal en mode Ollama seul |

---

## Références

- [tritton_server/README.md](tritton_server/README.md)
- [api/README.md](api/README.md)
- [rendu/devweb/README.md](rendu/devweb/README.md)
- [ARCHITECTURE.md](ARCHITECTURE.md)
