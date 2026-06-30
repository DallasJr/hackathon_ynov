# Architecture — TechCorp Phi-3.5-Financial

Description des couches, flux de données, interactions entre composants et structure du dépôt.

---

## Architecture logique

Le système se compose de **quatre couches** distinctes :

| Couche | Composant | Responsabilité |
|--------|-----------|----------------|
| Présentation | `rendu/devweb/` | Interface chat, historique localStorage, indicateur connexion |
| API | `api/` (FastAPI) | Contrat REST stable, CORS, proxy Triton |
| Inférence | Triton + `model_repository/` | Chargement modèle GPU, génération tokens |
| Données / modèles | `models/`, `datasets/`, `medical_dataset/` | Poids LoRA, datasets, pipeline R&D |

Le pipeline **médical** est un chemin parallèle (entraînement Colab/local) qui ne traverse pas la stack Triton de production.

---

## Flux de données — chat production

```mermaid
sequenceDiagram
    participant U as Utilisateur
    participant W as Frontend (devweb)
    participant A as API FastAPI :8080
    participant T as Triton :8000
    participant M as model.py (GPU)

    U->>W: Saisie message
    W->>A: POST /chat {"message": "..."}
    A->>A: Validation Pydantic (ChatRequest)
    A->>T: POST /v2/models/phi35_financial/infer
    Note over A,T: text_input BYTES, shape [1,1]
    T->>M: Décodage prompt utilisateur
    M->>M: Format Phi-3 + prompt système finance
    M->>M: generate() HuggingFace
    M-->>T: text_output
    T-->>A: JSON outputs
    A-->>W: {"model", "message", "response"}
    W-->>U: Affichage (effet typewriter)
```

### Flux health check

```mermaid
sequenceDiagram
    participant W as Frontend
    participant A as API
    participant T as Triton

    loop Toutes les 30 s
        W->>A: POST /health
        A->>T: GET /v2/health/ready
        T-->>A: 200 ou 503
        A-->>W: status ok / degraded
    end
    W->>A: GET /status
    A-->>W: version, triton_url, uptime
```

---

## Stack de déploiement Docker

```mermaid
flowchart TB
    subgraph host["Hôte (ports exposés)"]
        WEB["web :3000<br/>nginx alpine"]
        API["api :8080<br/>FastAPI"]
        TRITON["triton :8000-8002<br/>NVIDIA Triton"]
    end

    subgraph volumes["Volumes"]
        HF["hf-cache<br/>poids HuggingFace"]
        STATIC["rendu/devweb<br/>lecture seule"]
    end

    USER((Utilisateur)) --> WEB
    WEB -->|HTTP REST| API
    API -->|HTTP v2 infer| TRITON
    TRITON --> HF
    WEB --> STATIC
    TRITON -->|GPU| MODEL["phi35_financial/1/model.py"]
    MODEL --> LORA["models/phi3_financial<br/>(si USE_LORA=true)"]
```

---

## Backend Triton (`model.py`)

Fichier : `model_repository/phi35_financial/1/model.py`

### Initialisation

1. Lit paramètres depuis `config.pbtxt` et variables d'environnement (`HF_MODEL`, `USE_LORA`, etc.).
2. Si `USE_LORA=true` → force la base `microsoft/Phi-3-mini-4k-instruct` et charge `PeftModel`.
3. Sinon → charge `HF_MODEL` (défaut Phi-3.5-mini-instruct).
4. Tokenizer aligné sur le modèle de base ; dtype FP16 sur GPU.

### Inférence

1. Entrée Triton : tenseur `text_input` (chaîne utilisateur).
2. Formatage prompt Phi-3 :

```
<|system|>
{FINANCIAL_SYSTEM_PROMPT}<|end|>
<|user|>
{message}<|end|>
<|assistant|>
```

3. Génération avec `max_new_tokens`, `temperature`, `top_p`, `repetition_penalty`, `do_sample`.
4. Sortie : `text_output` (réponse assistant uniquement, sans répétition du prompt).

Prompt système (extrait) : assistant financier pour les analystes TechCorp Industries.

---

## API REST (`api/`)

| Fichier | Rôle |
|---------|------|
| `main.py` | Routes FastAPI, CORS, gestion erreurs 502 |
| `schemas.py` | Modèles Pydantic requête/réponse |
| `triton_client.py` | Client HTTP async (httpx) vers Triton |
| `Dockerfile` | Image légère sans PyTorch |

Le client Triton réutilise le format de payload de `scripts/triton_test_client.py` :

- Entrée : `text_input`, `datatype: BYTES`, `shape: [1, 1]`
- Sortie demandée : `text_output`

---

## Frontend (`rendu/devweb/`)

| Fichier | Rôle |
|---------|------|
| `index.html` | Structure page chat |
| `js/config.js` | URL API, constantes |
| `js/api.js` | Client REST (`/chat`, `/health`, `/status`) |
| `js/chat.js` | Messages, localStorage, effet typewriter |
| `js/app.js` | Point d'entrée, polling santé |
| `css/app.css` | Thème TechCorp (navy / or) |

Pas de streaming SSE : la réponse complète est reçue en une requête HTTP.

---

## Pipeline médical (expérimental, hors production)

```mermaid
flowchart LR
    HF_DS["HF ruslanmv/<br/>ai-medical-chatbot"]
    VAL["validate_medical_<br/>dataset.py"]
    CLEAN["clean_medical_<br/>dataset.py"]
    TRAIN["train_medical_<br/>model.py"]
    ADAPTER["models/phi3_medical/"]

    HF_DS --> VAL
    VAL --> CLEAN
    CLEAN -->|Alpaca JSON| TRAIN
    TRAIN -->|QLoRA 4-bit| ADAPTER
```

- Base : `microsoft/Phi-3.5-mini-instruct`
- Sortie : adapter LoRA dans `models/phi3_medical/` (gitignored après entraînement)
- **Séparé** de `models/phi3_financial/` (ne pas modifier)

---

## Structure du dépôt

```
hackathon_ynov-1/
├── README.md                 # Vue d'ensemble (ce dépôt)
├── INSTALL.md
├── DEPLOYMENT.md
├── ARCHITECTURE.md           # Ce fichier
├── SECURITY.md
├── API.md
├── MODEL.md
├── CONSIGNES.md              # Consignes hackathon
├── docker-compose.yml        # triton + api + web
├── .env.example
│
├── api/                      # Couche API REST
│   ├── main.py
│   ├── schemas.py
│   ├── triton_client.py
│   ├── Dockerfile
│   └── requirements.txt
│
├── model_repository/
│   └── phi35_financial/
│       ├── config.pbtxt      # Config Triton (GPU, batching)
│       └── 1/model.py        # Backend Python HF
│
├── models/
│   └── phi3_financial/       # Adapter LoRA finance (Phi-3-mini)
│
├── tritton_server/
│   └── Dockerfile            # Image Triton + deps
│
├── rendu/
│   ├── devweb/               # Frontend chat
│   └── infra/                # Notes INFRA
│
├── scripts/
│   ├── simple_chat.py        # Chat local 4-bit
│   ├── train_finance_model.py
│   ├── triton_test_client.py
│   ├── training/
│   │   └── train_medical_model.py
│   └── requirements-medical.txt
│
├── medical_dataset/            # Pipeline médical R&D
│   ├── config/
│   ├── scripts/
│   ├── processed/
│   └── finetune_medical_lora_colab.ipynb
│
├── datasets/
│   └── finance_dataset_final.json   # ⚠ empoisonné
│
├── docs/
│   ├── api/REST_API.md
│   └── ia/PHI35_FINANCIAL.md
│
├── tests/                    # pytest (unit, api, security, integration)
├── logs/                     # Archives équipe précédente
└── ollama_server/            # Alternative Ollama (Modelfile)
```

---

## Interactions entre équipes hackathon

| Filière | Consomme | Produit |
|---------|----------|---------|
| INFRA | `docker-compose.yml`, GPU | Triton `:8000` |
| DEV WEB | API `:8080` | Interface `:3000` |
| IA | Triton, scripts test | Validation modèle, Colab médical |
| DATA | `datasets/`, `medical_dataset/` | Rapports qualité |
| CYBER | `tests/security/`, `logs/` | Rapport audit |

---

## Décisions d'architecture

| Décision | Justification |
|----------|---------------|
| Triton vs Ollama | API standard `/v2`, batching, métriques ; bonus INFRA |
| API séparée de Triton | Image légère, redémarrage rapide, contrat REST stable pour le frontend |
| `USE_LORA=false` par défaut | LoRA entraîné sur Phi-3-mini, incompatible Phi-3.5 |
| nginx pour le frontend | Servir les fichiers statiques sans Node.js |
| Volume `hf-cache` | Éviter re-téléchargement HF à chaque rebuild |
| Tests sécurité en gate | Détecter dataset empoisonné avant production |

---

## Références

- [DEPLOYMENT.md](DEPLOYMENT.md) — procédures de déploiement
- [MODEL.md](MODEL.md) — modes Phi-3.5 / LoRA / médical
- [API.md](API.md) — contrat REST
- [SECURITY.md](SECURITY.md) — menaces et remédiation
