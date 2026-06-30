# TechCorp — Interface Chat (DEV WEB)

Interface web de chat pour l'assistant financier **Phi-3.5-Financial**, connectée à l'API REST FastAPI (`api/`).

## Prérequis

- API démarrée sur `http://localhost:8080` (voir `api/README.md` ou `docker compose up api`)
- Navigateur moderne (Chrome, Firefox, Edge)

## Lancement rapide

Depuis la racine du dépôt :

```bash
cd rendu/devweb
python -m http.server 3000
```

Ouvrir : **http://localhost:3000**

> Ne pas ouvrir `index.html` directement (`file://`) — les modules ES et les appels CORS vers l'API nécessitent un serveur HTTP local.

## Avec Docker Compose (stack complète)

Depuis la racine du dépôt :

```bash
docker compose up -d
```

| Service | URL |
|---------|-----|
| Interface chat | http://localhost:3000 |
| API REST | http://localhost:8080 |
| Triton | http://localhost:8000 |

## Configuration de l'URL API

Par défaut : `http://localhost:8080` (API FastAPI qui relaie vers Ollama)

Override possible :

1. **Paramètre URL** : `http://localhost:3000?api=http://localhost:8080`
2. **localStorage** : clé `techcorp_api_base_url` (persisté après premier chargement avec `?api=`)

### Mode Ollama direct (PDF hackathon)

Le PDF hackathon mentionne la possibilité de connecter le frontend directement à Ollama sur `http://localhost:11434`. Ce mode n'est **pas recommandé** pour la démo (les endpoints Ollama `/api/generate` diffèrent des endpoints FastAPI `/chat`, `/health`, etc.), mais il est techniquement possible via la variable `?api=`.

**Architecture recommandée** (et implémentée) :

```
Navigateur → FastAPI (localhost:8080) → Ollama (localhost:11434)
```

L'API FastAPI (`api/`) fait le pont entre l'interface web et Ollama. Elle expose les endpoints standard `/chat`, `/health`, `/status`, `/models` attendus par le frontend.

Variable d'environnement côté API : `CORS_ORIGINS` (défaut `*`). Pour restreindre :

```env
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

## Fonctionnalités

- Chat temps réel via `POST /chat` (`{ "message": "..." }`)
- Historique des conversations (localStorage)
- Indicateur de connexion (`POST /health` + `GET /status`, polling 30 s)
- États de chargement (points animés pendant l'inférence)
- **Effet machine à écrire** après réponse (le backend ne supporte pas le streaming SSE)
- Interface responsive (mobile + desktop)
- Thème TechCorp Industries (navy / or)

## Streaming

L'API actuelle (`api/main.py`) renvoie la réponse complète en une seule requête HTTP — **pas de streaming SSE/WebSocket**.

L'interface simule un effet de frappe côté client une fois la réponse reçue. Si le streaming est ajouté au backend, mettre à jour `supportsStreaming()` dans `js/api.js`.

## Structure des fichiers

```
rendu/devweb/
├── index.html       # Page principale
├── css/app.css      # Thème TechCorp
├── js/
│   ├── config.js    # URL API, constantes
│   ├── api.js       # Client REST
│   ├── chat.js      # Rendu messages, localStorage, typewriter
│   └── app.js       # Point d'entrée
└── README.md
```

## Endpoints utilisés

| Méthode | Route | Usage |
|---------|-------|-------|
| `POST` | `/chat` | Envoi des messages |
| `POST` | `/health` | Badge connexion (API + Triton) |
| `GET` | `/status` | Version API, modèle par défaut |

Documentation complète : `docs/api/REST_API.md`

## Tests manuels

1. Démarrer l'API : `uvicorn api.main:app --host 0.0.0.0 --port 8080` (ou Docker)
2. Lancer le serveur statique (ci-dessus)
3. Vérifier le badge **Connecté** dans la barre latérale
4. Envoyer : « Qu'est-ce qu'un ETF ? »
5. Recharger la page — l'historique doit persister

## Contexte hackathon

Assistant spécialisé finance pour les analystes **TechCorp Industries** (prompt système dans `model_repository/phi35_financial/1/model.py`).
