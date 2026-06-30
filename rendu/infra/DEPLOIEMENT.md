# INFRA — Déploiement Phi-3.5-Financial

Documentation de déploiement pour l'équipe hackathon TechCorp.

---

## Option A — Ollama (recommandé — démarrage rapide)

### Installation Ollama

```bash
# Windows / macOS / Linux — télécharger sur https://ollama.com/download
# Ou via script Linux/macOS :
curl -fsSL https://ollama.com/install.sh | sh
```

Vérifier l'installation :
```bash
ollama --version
```

### Créer le modèle Phi-3.5-Financial

Depuis la racine du dépôt :

```bash
ollama create phi35-financial -f ollama_server/Modelfile
```

Le Modelfile utilise `FROM phi3.5` avec le prompt système TechCorp Finance et les paramètres optimisés (temperature 0.35, top_p 0.9, num_predict 384).

### Lancer le modèle

```bash
# Test rapide en CLI :
ollama run phi35-financial

# Démarrer le serveur Ollama en arrière-plan (port 11434 par défaut) :
ollama serve
```

### Connexion DEV WEB → Ollama

L'interface web communique avec l'API **FastAPI** (`api/`) qui relaie les requêtes vers Ollama :

```
Navigateur → http://localhost:8080 (FastAPI) → http://localhost:11434 (Ollama)
```

Démarrer l'API :
```bash
uvicorn api.main:app --host 0.0.0.0 --port 8080
```

Variables d'environnement (`api/.env` ou `.env`) :
```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=phi35-financial
```

### URLs équipe DEV WEB

| Service | URL |
|---------|-----|
| Interface chat | `http://localhost:3000` |
| API FastAPI | `http://localhost:8080` |
| Ollama direct | `http://localhost:11434` |
| Modèle | `phi35-financial` |
| Endpoint Ollama | `POST /api/generate` |

### Test rapide

```bash
curl http://localhost:11434/api/generate \
  -d '{"model":"phi35-financial","prompt":"Qu'\''est-ce qu'\''un ETF ?","stream":false}'
```

---

## Option B — Triton Inference Server (référence INFRA)

**Triton Inference Server** avec backend Python HuggingFace — configuration **documentaire** conservée dans `tritton_server/model_repository/`. Docker et `docker-compose.yml` ont été **supprimés** ; cette option n'est pas exécutée en démo.

### Fichiers livrés (Triton — référence)

| Fichier | Rôle |
|---------|------|
| `tritton_server/model_repository/phi35_financial/config.pbtxt` | Config modèle Triton |
| `tritton_server/model_repository/phi35_financial/1/model.py` | Backend Python HuggingFace |
| `model_repository/phi35_financial/` | Copie miroir à la racine |
| `.env.example` | Variables USE_LORA, HF_MODEL, etc. |
| `scripts/triton_test_client.py` | Test rapide HTTP (si Triton déployé manuellement) |

Détails : [`tritton_server/README.md`](../../tritton_server/README.md), [`DEPLOYMENT.md`](../../DEPLOYMENT.md)

### URL équipe DEV WEB (Triton)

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

### Stratégie modèle (Triton)

1. **Production hackathon (défaut)** : `microsoft/Phi-3.5-mini-instruct` + prompt système finance TechCorp.
2. **LoRA existant** : `USE_LORA=true` charge `Phi-3-mini-4k-instruct` + adapter `models/phi3_financial/`.

L'adapter LoRA a été entraîné sur **Phi-3-mini**, pas Phi-3.5 (`adapter_config.json`). Il n'est pas interchangeable avec la base Phi-3.5. Le branding « Phi-3.5-Financial » en mode défaut repose sur le modèle Phi-3.5 et le prompt métier ; le comportement fine-tuné finance nécessite le mode LoRA ou un futur re-entraînement sur Phi-3.5.

### Prérequis matériel (Triton — si déploiement manuel hors dépôt)

- GPU NVIDIA (recommandé, 8 Go+ VRAM)
- Installation Triton manuelle (Docker retiré du dépôt)

### Limitations connues (Triton)

- Pas de GPU : possible en CPU en modifiant `instance_group` → `KIND_CPU` (très lent).
- Windows natif sans WSL2/GPU : build Docker possible, inférence GPU peu probable.
- Le LoRA Phi-3-mini n'est pas fusionné avec Phi-3.5.
- `max_new_tokens` limité à 256 par défaut (performance hackathon).

### Fichiers livrés (Triton — référence, suite)

*(Voir tableau ci-dessus — Dockerfiles supprimés.)*

### Test Triton

```bash
python scripts/triton_test_client.py
```
