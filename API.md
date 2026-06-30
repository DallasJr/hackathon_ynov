# API REST — TechCorp Chat

Documentation des endpoints REST exposés par l'API FastAPI (`api/`). L'API fait office de **proxy** entre le frontend DEV WEB et **Triton Inference Server** (`phi35_financial`).

Documentation complémentaire (détail fichier par fichier) : [docs/api/REST_API.md](docs/api/REST_API.md).

---

## Base URL

| Environnement | URL |
|---------------|-----|
| Docker Compose | http://localhost:8080 |
| Développement local | http://localhost:8080 |
| Réseau Docker (api → triton) | `TRITON_URL=http://triton:8000` |

Swagger interactif : http://localhost:8080/docs

---

## Architecture

```
Frontend (rendu/devweb)
        │  HTTP :8080
        ▼
   api/main.py  (FastAPI)
        │  HTTP :8000
        ▼
   Triton  POST /v2/models/phi35_financial/infer
        │
        ▼
   model_repository/phi35_financial/1/model.py
```

---

## Sécurité (hackathon)

**Aucune authentification** n'est implémentée. L'API est ouverte sur le réseau local. Pour une mise en production, ajouter au minimum un reverse proxy (nginx/Traefik), du rate limiting et une authentification (JWT, clé API). Voir [SECURITY.md](SECURITY.md).

CORS configurable via `CORS_ORIGINS` (défaut `*`, ou liste séparée par des virgules).

---

## Endpoints

| Méthode | Route | Description |
|---------|-------|-------------|
| `POST` | `/chat` | Envoyer un message, recevoir la réponse du modèle |
| `POST` | `/health` | Santé API + proxy santé Triton |
| `GET` | `/models` | Liste des modèles exposés par Triton |
| `GET` | `/status` | Informations sur l'API (version, uptime) |

---

## POST /chat

Envoie un message utilisateur et retourne la réponse générée par le modèle.

### Requête

**Headers :** `Content-Type: application/json`

**Body :**

| Champ | Type | Requis | Description |
|-------|------|--------|-------------|
| `message` | string | Oui | Message utilisateur (`min_length=1`) |
| `model` | string | Non | Nom modèle Triton (défaut : `phi35_financial`) |

**Exemple :**

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Qu'\''est-ce qu'\''un ETF ?"}'
```

**Avec modèle explicite :**

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Explain diversification.", "model": "phi35_financial"}'
```

### Réponse 200

```json
{
  "model": "phi35_financial",
  "message": "Qu'est-ce qu'un ETF ?",
  "response": "Un ETF (Exchange-Traded Fund) est un fonds..."
}
```

### Erreurs

| Code | Cause |
|------|-------|
| 422 | Body invalide (message vide) |
| 502 | Triton indisponible ou erreur inférence |

**Exemple 502 :**

```json
{
  "detail": "Erreur inférence Triton (phi35_financial): ..."
}
```

### Mapping Triton

L'API transforme `message` → payload Triton :

```json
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

---

## POST /health

Vérifie la santé de l'API et proxifie `GET /v2/health/ready` de Triton.

### Requête

```bash
curl -X POST http://localhost:8080/health
```

### Réponse 200 — Triton prêt

```json
{
  "status": "ok",
  "api": "ok",
  "triton_ready": true,
  "triton_status_code": 200,
  "triton_detail": ""
}
```

### Réponse 200 — Triton non prêt (dégradé)

```json
{
  "status": "degraded",
  "api": "ok",
  "triton_ready": false,
  "triton_status_code": 503,
  "triton_detail": "..."
}
```

L'API reste joignable (`api: ok`) même si Triton n'est pas prêt.

---

## GET /models

Liste les modèles exposés par Triton (`GET /v2/models`).

### Requête

```bash
curl http://localhost:8080/models
```

### Réponse 200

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

### Erreur 502

Triton inaccessible.

---

## GET /status

Informations sur l'API : version, URL Triton configurée, modèle par défaut, uptime.

### Requête

```bash
curl http://localhost:8080/status
```

### Réponse 200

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

## Suite de tests curl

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

### Alternative — test Triton direct (sans API)

```bash
python scripts/triton_test_client.py
```

---

## Variables d'environnement

| Variable | Défaut | Description |
|----------|--------|-------------|
| `API_PORT` | `8080` | Port hôte Docker pour l'API |
| `TRITON_URL` | `http://localhost:8000` | URL Triton ; `http://triton:8000` en Compose |
| `TRITON_MODEL` | `phi35_financial` | Nom du modèle (`config.pbtxt`) |
| `TRITON_INFER_TIMEOUT` | `120` | Timeout inférence (secondes) |
| `TRITON_HEALTH_TIMEOUT` | `5` | Timeout health check |
| `CORS_ORIGINS` | `*` | Origines CORS (`*` ou liste CSV) |

Définies dans `.env.example`. Voir [INSTALL.md](INSTALL.md).

---

## Schémas Pydantic

Fichier : `api/schemas.py`

| Modèle | Usage |
|--------|-------|
| `ChatRequest` | Body `POST /chat` |
| `ChatResponse` | Réponse `POST /chat` |
| `HealthResponse` | Réponse `POST /health` |
| `ModelsResponse` | Réponse `GET /models` |
| `StatusResponse` | Réponse `GET /status` |

---

## Tests automatisés

```bash
pytest tests/api/ -v
pytest tests/unit/test_schemas.py tests/unit/test_triton_client.py -v
```

Tests d'intégration (API live) :

```bash
export API_URL=http://localhost:8080
pytest tests/integration/test_api_live.py -v -m integration
```

Voir [tests/README.md](tests/README.md).

---

## Ce qui n'est pas supporté

- **Streaming SSE / WebSocket** — réponse complète en une requête HTTP
- **Authentification** — non implémentée
- **Historique côté serveur** — géré par le frontend (localStorage)

---

## Références

- [ARCHITECTURE.md](ARCHITECTURE.md) — flux de données
- [DEPLOYMENT.md](DEPLOYMENT.md) — déploiement API
- [api/README.md](api/README.md) — démarrage rapide
