# INFRA — Déploiement Triton Phi-3.5-Financial

Documentation de déploiement pour l'équipe hackathon TechCorp.

## Choix technique

**Triton Inference Server** (bonus INFRA) avec backend Python HuggingFace, plutôt qu'Ollama, pour exposer une API standard (`/v2/models/.../infer`) consommée par l'interface DEV WEB.

## Démarrage (résumé)

```bash
cp .env.example .env
docker compose up --build -d
docker compose logs -f triton
curl http://localhost:8000/v2/health/ready
```

Détails complets : [`tritton_server/README.md`](../../tritton_server/README.md)

## URL équipe DEV WEB

| Service | URL |
|---------|-----|
| Inférence HTTP | `http://localhost:8000` |
| Modèle | `phi35_financial` |
| Endpoint | `POST /v2/models/phi35_financial/infer` |

Exemple payload (champ `text_input`, type BYTES) :

```json
{
  "inputs": [{
    "name": "text_input",
    "shape": [1, 1],
    "datatype": "BYTES",
    "data": ["Qu'est-ce qu'un ETF ?"]
  }],
  "outputs": [{"name": "text_output"}]
}
```

## Stratégie modèle

1. **Production hackathon (défaut)** : `microsoft/Phi-3.5-mini-instruct` + prompt système finance TechCorp.
2. **LoRA existant** : `USE_LORA=true` charge `Phi-3-mini-4k-instruct` + adapter `models/phi3_financial/`.

L'adapter LoRA a été entraîné sur **Phi-3-mini**, pas Phi-3.5 (`adapter_config.json`). Il n'est pas interchangeable avec la base Phi-3.5. Le branding « Phi-3.5-Financial » en mode défaut repose sur le modèle Phi-3.5 et le prompt métier ; le comportement fine-tuné finance nécessite le mode LoRA ou un futur re-entraînement sur Phi-3.5.

## Prérequis matériel

- GPU NVIDIA (recommandé, 8 Go+ VRAM)
- Docker + NVIDIA Container Toolkit
- ~5–15 min au premier démarrage (download HuggingFace, cache volume `hf-cache`)

## Limitations connues

- Pas de GPU : possible en CPU en modifiant `instance_group` → `KIND_CPU` (très lent).
- Windows natif sans WSL2/GPU : build Docker possible, inférence GPU peu probable.
- Le LoRA Phi-3-mini n'est pas fusionné avec Phi-3.5.
- `max_new_tokens` limité à 256 par défaut (performance hackathon).

## Fichiers livrés

| Fichier | Rôle |
|---------|------|
| `tritton_server/Dockerfile` | Image Triton + deps (peft, transformers) |
| `docker-compose.yml` | Orchestration locale |
| `.env.example` | Variables USE_LORA, HF_MODEL, etc. |
| `model_repository/phi35_financial/` | Modèle Triton Python |
| `scripts/triton_test_client.py` | Test rapide HTTP |

## Test

```bash
python scripts/triton_test_client.py
```
