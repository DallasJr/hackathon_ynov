# Triton Inference Server — Phi-3.5-Financial

Déploiement local du modèle **Phi-3.5-Financial** via [NVIDIA Triton Inference Server](https://github.com/triton-inference-server/server) et le backend Python HuggingFace.

## Architecture

```
hackathon_ynov-1/
├── docker-compose.yml              # Lance Triton (build depuis la racine)
├── .env.example                    # Variables d'environnement
├── model_repository/
│   └── phi35_financial/
│       ├── config.pbtxt            # Config Triton (GPU, batching)
│       └── 1/model.py              # Backend Python (HF + LoRA optionnel)
├── models/phi3_financial/          # Adapter LoRA (base Phi-3-mini)
└── tritton_server/
    └── Dockerfile
```

## Modèle : Phi-3.5 vs LoRA Phi-3-mini

| Mode | Base HF | LoRA | Usage |
|------|---------|------|-------|
| **Défaut** (`USE_LORA=false`) | `microsoft/Phi-3.5-mini-instruct` | Non | Aligné branding « Phi-3.5-Financial » + prompt système finance |
| **LoRA** (`USE_LORA=true`) | `microsoft/Phi-3-mini-4k-instruct` | `models/phi3_financial/` | Fine-tune finance réel (adapter entraîné sur Phi-3-mini) |

> **Incompatibilité connue** : l'adapter dans `models/phi3_financial/adapter_config.json` cible `Phi-3-mini-4k-instruct`, pas Phi-3.5. Les poids LoRA ne peuvent pas être appliqués sur Phi-3.5. En mode défaut, « Financial » = prompt système TechCorp ; le LoRA nécessite un re-entraînement sur Phi-3.5 pour fusion complète.

## Prérequis

- Docker + Docker Compose v2
- **NVIDIA GPU** + [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html) (recommandé, ~4–8 Go VRAM)
- Connexion Internet au premier démarrage (téléchargement des poids HuggingFace)

## Démarrage rapide

Depuis la **racine du dépôt** :

```bash
# Copier la config d'environnement
cp .env.example .env

# Build + run (Phi-3.5, mode par défaut)
docker compose up --build -d

# Suivre les logs (le premier chargement peut prendre 5–15 min)
docker compose logs -f triton
```

### Mode LoRA (Phi-3-mini + adapter finance)

```bash
# Dans .env :
# USE_LORA=true
# HF_MODEL=microsoft/Phi-3-mini-4k-instruct

docker compose up --build -d
```

## Vérification

### Santé du serveur

```bash
curl http://localhost:8000/v2/health/ready
# {"status":"ready"} ou HTTP 200
```

### Inférence HTTP

```bash
curl -X POST http://localhost:8000/v2/models/phi35_financial/infer \
  -H "Content-Type: application/json" \
  -d '{
    "inputs": [
      {
        "name": "text_input",
        "shape": [1, 1],
        "datatype": "BYTES",
        "data": ["What is compound interest?"]
      }
    ],
    "outputs": [{"name": "text_output"}]
  }'
```

### Script Python (optionnel)

```bash
pip install tritonclient[http]
python scripts/triton_test_client.py
```

## Endpoints

| Port | Protocole | Usage |
|------|-----------|-------|
| 8000 | HTTP/REST | Inférence (`/v2/models/phi35_financial/infer`) |
| 8001 | gRPC | Inférence haute perf |
| 8002 | HTTP | Métriques Prometheus |

URL pour l'équipe **DEV WEB** : `http://localhost:8000`

## Build manuel (sans Compose)

```bash
docker build -f tritton_server/Dockerfile -t techcorp-triton-phi35:latest .

docker run --gpus all -p 8000:8000 -p 8001:8001 -p 8002:8002 \
  -e USE_LORA=false \
  -e MAX_NEW_TOKENS=256 \
  -v triton-hf-cache:/opt/tritonserver/model_repository/phi35_financial/hf-cache \
  techcorp-triton-phi35:latest
```

## Performance (`config.pbtxt`)

- `max_batch_size: 4` + `dynamic_batching` (latence ~100 ms max en file)
- `instance_group` : 1 instance GPU (`gpus: [0]`)
- `max_new_tokens: 384` (évite la génération excessive ; réglable via `MAX_NEW_TOKENS`)
- `temperature: 0.35`, `top_p: 0.9`, `repetition_penalty: 1.08` (domaine finance factuel)
- Surcharge : `TEMPERATURE`, `TOP_P`, `REPETITION_PENALTY`, `DO_SAMPLE` dans `.env`
- `use_cache: true` dans `model.py` (KV-cache activé)

Pour CPU uniquement (lent, debug) : remplacer `KIND_GPU` par `KIND_CPU` dans `model_repository/phi35_financial/config.pbtxt` et lancer sans `--gpus`.

## Dépannage

| Problème | Solution |
|----------|----------|
| `CUDA out of memory` | Réduire `MAX_NEW_TOKENS` ou utiliser une GPU avec plus de VRAM |
| Health check timeout | Premier pull HF long ; augmenter `start_period` dans compose |
| Pas de GPU sur Windows | WSL2 + NVIDIA drivers ; ou tester sur machine Linux/GPU cloud |
| LoRA ne charge pas | Vérifier `USE_LORA=true` et présence de `models/phi3_financial/adapter_model.safetensors` |

## Références

- [Triton + HuggingFace Quick Deploy](https://github.com/triton-inference-server/tutorials/tree/main/Quick_Deploy/HuggingFaceTransformers)
- `scripts/simple_chat.py` — même logique LoRA en local hors Triton
- `ollama_server/Modelfile` — alternative Ollama (Phi-3.5 natif)
