# API REST — Documentation technique

API FastAPI qui fait office de proxy entre l'équipe **DEV WEB** et **Triton Inference Server** (`phi35_financial`).

> **Sécurité (hackathon)** : aucune authentification n'est implémentée. L'API est ouverte sur le réseau local. Pour une mise en production, ajouter au minimum un reverse proxy (nginx/Traefik), du rate limiting et une authentification (JWT, clé API). Documenter ce risque pour les reviewers.

---

## Architecture

```
Frontend (rendu/devweb)
        │
        ▼  HTTP :8080
   api/main.py  (FastAPI)
        │
        ▼  HTTP :8000
   Triton  /v2/models/phi35_financial/infer
        │
        ▼
   model_repository/phi35_financial/1/model.py
```

---

## Fichiers — rôle, réutilisation, justification

### `api/__init__.py`

| | |
|---|---|
| **Rôle** | Marque `api` comme package Python importable par `uvicorn api.main:app`. |
| **Réutilisé** | Convention standard Python du dépôt (`scripts/`, `medical_dataset/scripts/`). |
| **Pourquoi** | Permet le lancement depuis la racine du repo et le `PYTHONPATH=/app` dans le Dockerfile. |

---

### `api/schemas.py`

| | |
|---|---|
| **Rôle** | Modèles Pydantic pour valider les requêtes/réponses JSON des 4 endpoints. |
| **Réutilisé** | Aligné sur le contrat Triton : champ `message` côté API → `text_input` (BYTES) côté Triton ; réponse `text_output` → champ `response`. |
| **Pourquoi** | Sépare la surface REST (ergonomique pour le frontend) du format bas niveau Triton documenté dans `tritton_server/README.md`. |

Modèles :
- `ChatRequest` / `ChatResponse` — `/chat`
- `HealthResponse` — `/health`
- `ModelsResponse` — `/models`
- `StatusResponse` — `/status`

---

### `api/triton_client.py`

| | |
|---|---|
| **Rôle** | Client HTTP asynchrone vers Triton (health, liste modèles, inférence). |
| **Réutilisé** | **Logique copiée de `scripts/triton_test_client.py`** : même URL, même modèle `phi35_financial`, même payload `inputs`/`outputs` avec `text_input` / `text_output`, `datatype: BYTES`, `shape: [1, 1]`. |
| **Pourquoi** | Évite de dupliquer le format d'inférence ; un seul endroit à maintenir si le schéma Triton change. `httpx` remplace `requests` pour compatibilité async FastAPI. |

Fonctions clés :
- `build_infer_payload(prompt)` — identique au test client
- `TritonClient.infer()` → `POST /v2/models/{model}/infer`
- `TritonClient.health_ready()` → `GET /v2/health/ready`
- `TritonClient.list_models()` → `GET /v2/models`

Variables d'environnement lues ici : `TRITON_URL`, `TRITON_MODEL`, `TRITON_INFER_TIMEOUT`, `TRITON_HEALTH_TIMEOUT`.

---

### `api/main.py`

| | |
|---|---|
| **Rôle** | Application FastAPI : routes, CORS, gestion d'erreurs HTTP 502 si Triton indisponible. |
| **Réutilisé** | Délègue toute communication Triton à `triton_client.py` ; ne modifie pas le serveur Triton existant. |
| **Pourquoi** | Point d'entrée unique pour le frontend ; masque la complexité du protocole Triton v2. |

CORS configurable via `CORS_ORIGINS` (`*` par défaut, ou liste `http://localhost:3000,http://localhost:5173`).

---

### `api/requirements.txt`

| | |
|---|---|
| **Rôle** | Dépendances légères de l'API uniquement (pas de torch/transformers). |
| **Réutilisé** | Complète `scripts/requirements.txt` (entraînement local) sans le remplacer. |
| **Pourquoi** | Image Docker API ~150 Mo vs plusieurs Go si on incluait PyTorch. |

---

### `api/Dockerfile`

| | |
|---|---|
| **Rôle** | Image `python:3.11-slim` + uvicorn sur le port 8080. |
| **Réutilisé** | Même pattern de build que `tritton_server/Dockerfile` (contexte racine du repo). |
| **Pourquoi** | Service indépendant de Triton ; redémarrage rapide sans recharger le modèle GPU. |

---

### `api/README.md`

| | |
|---|---|
| **Rôle** | Guide de démarrage rapide (lien vers ce document). |
| **Réutilisé** | Style des README existants (`tritton_server/README.md`, `medical_dataset/README.md`). |
| **Pourquoi** | Point d'entrée pour les développeurs qui ouvrent le dossier `api/`. |

---

### `docker-compose.yml` (modification)

| | |
|---|---|
| **Rôle** | Ajout du service `api` sans modifier le service `triton` existant. |
| **Réutilisé** | Service `triton` inchangé (ports 8000–8002, healthcheck, GPU). |
| **Pourquoi** | `TRITON_URL=http://triton:8000` en réseau Docker ; `depends_on: service_healthy` attend que Triton soit prêt avant de démarrer l'API. |

---

### `.env.example` (modification)

| | |
|---|---|
| **Rôle** | Variables `API_PORT`, `TRITON_URL`, `TRITON_MODEL`, timeouts, `CORS_ORIGINS`. |
| **Réutilisé** | Variables Triton existantes conservées. |
| **Pourquoi** | Un seul fichier `.env` pour Compose Triton + API. |

---

## Connexion à Triton

L'inférence suit exactement le flux documenté dans `rendu/infra/DEPLOIEMENT.md` :

```
POST {TRITON_URL}/v2/models/phi35_financial/infer
Content-Type: application/json

{
  "inputs": [{
    "name": "text_input",
    "shape": [1, 1],
    "datatype": "BYTES",
    "data": ["<message utilisateur>"]
  }],
  "outputs": [{"name": "text_output"}]
}
```

Le backend Python (`model_repository/phi35_financial/1/model.py`) reçoit `text_input`, applique le prompt système finance TechCorp, génère via HuggingFace, et renvoie `text_output`.

---

## Endpoints — exemples

Base URL locale : `http://localhost:8080`

### `POST /chat`

Envoie un message et retourne la réponse du modèle.

**Requête :**

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Qu'\''est-ce qu'\''un ETF ?"}'
```

**Réponse (200) :**

```json
{
  "model": "phi35_financial",
  "message": "Qu'est-ce qu'un ETF ?",
  "response": "Un ETF (Exchange-Traded Fund) est un fonds..."
}
```

**Erreur Triton indisponible (502) :**

```json
{
  "detail": "Erreur inférence Triton (phi35_financial): ..."
}
```

Modèle optionnel :

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Explain diversification.", "model": "phi35_financial"}'
```

---

### `POST /health`

Santé de l'API + proxy vers `GET /v2/health/ready` de Triton.

**Requête :**

```bash
curl -X POST http://localhost:8080/health
```

**Réponse Triton prêt (200) :**

```json
{
  "status": "ok",
  "api": "ok",
  "triton_ready": true,
  "triton_status_code": 200,
  "triton_detail": ""
}
```

**Réponse Triton non prêt (200, status degraded) :**

```json
{
  "status": "degraded",
  "api": "ok",
  "triton_ready": false,
  "triton_status_code": 503,
  "triton_detail": "..."
}
```

---

### `GET /models`

Liste les modèles exposés par Triton (`GET /v2/models`).

**Requête :**

```bash
curl http://localhost:8080/models
```

**Réponse (200) :**

```json
{
  "models": [
    {
      "name": "phi35_financial",
      "versions": ["1"],
      "platform": "python",
      "inputs": [...],
      "outputs": [...]
    }
  ]
}
```

---

### `GET /status`

Informations sur l'API (version, URL Triton configurée, uptime).

**Requête :**

```bash
curl http://localhost:8080/status
```

**Réponse (200) :**

```json
{
  "api": "ok",
  "version": "1.0.0",
  "triton_url": "http://triton:8000",
  "default_model": "phi35_financial",
  "uptime_seconds": 42
}
```

---

## Tests complets (curl)

```bash
# 1. Statut API
curl http://localhost:8080/status

# 2. Santé (API + Triton)
curl -X POST http://localhost:8080/health

# 3. Modèles disponibles
curl http://localhost:8080/models

# 4. Chat
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Explain compound interest in one sentence."}'
```

Alternative : script de test existant (appel Triton direct, sans passer par l'API) :

```bash
python scripts/triton_test_client.py
```

---

## Variables d'environnement

| Variable | Défaut | Description |
|----------|--------|-------------|
| `API_PORT` | `8080` | Port hôte Docker pour l'API |
| `TRITON_URL` | `http://localhost:8000` | URL Triton (local) ; `http://triton:8000` en Compose |
| `TRITON_MODEL` | `phi35_financial` | Nom du modèle (`config.pbtxt`) |
| `TRITON_INFER_TIMEOUT` | `120` | Timeout inférence (secondes) |
| `TRITON_HEALTH_TIMEOUT` | `5` | Timeout health check |
| `CORS_ORIGINS` | `*` | Origines CORS autorisées |

---

## Ce qui n'a pas été modifié

- `model_repository/phi35_financial/` — backend Triton intact
- `tritton_server/Dockerfile` — image Triton inchangée
- `scripts/triton_test_client.py` — conservé pour tests directs Triton
- Ports Triton 8000/8001/8002 — inchangés
