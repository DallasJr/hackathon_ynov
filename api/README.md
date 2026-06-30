# API REST — TechCorp Chat (Triton)

Couche FastAPI entre le frontend DEV WEB et Triton Inference Server.

Documentation détaillée (fichier par fichier, exemples curl) : [`docs/api/REST_API.md`](../docs/api/REST_API.md).

## Démarrage rapide

### Avec Docker Compose (recommandé)

```bash
cp .env.example .env
docker compose up --build -d
# API : http://localhost:8080
# Triton : http://localhost:8000
```

### En local (Triton déjà lancé)

```bash
pip install -r api/requirements.txt
set TRITON_URL=http://localhost:8000   # PowerShell : $env:TRITON_URL="http://localhost:8000"
uvicorn api.main:app --reload --port 8080
```

## Endpoints

| Méthode | Route | Description |
|---------|-------|-------------|
| `POST` | `/chat` | Envoyer un message, recevoir la réponse du modèle |
| `POST` | `/health` | Santé API + proxy santé Triton |
| `GET` | `/models` | Liste des modèles exposés par Triton |
| `GET` | `/status` | Informations sur l'API |

Swagger interactif : http://localhost:8080/docs

## Sécurité (hackathon)

Aucune authentification n'est requise. **Ne pas exposer en production** sans reverse proxy, rate limiting et auth. Voir `docs/api/REST_API.md`.
