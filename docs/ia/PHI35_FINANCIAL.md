# Phi-3.5-Financial — Analyse technique et déploiement Triton

> **Statut production** : modèle financier validé pour déploiement via Triton / Ollama / chat local.  
> **Ne pas modifier** les artefacts dans `models/phi3_financial/` (poids LoRA entraînés).

---

## 1. Architecture actuelle

| Composant | Chemin | Rôle |
|-----------|--------|------|
| Adapter LoRA finance | `models/phi3_financial/` | Fine-tune sur **Phi-3-mini-4k-instruct** |
| Backend Triton | `model_repository/phi35_financial/1/model.py` | Inférence HF + LoRA optionnel |
| Config Triton | `model_repository/phi35_financial/config.pbtxt` | GPU, batching, hyperparamètres |
| Chat local | `scripts/simple_chat.py` | Test LoRA hors Triton (4-bit) |
| Entraînement finance | `scripts/train_finance_model.py` | Référence (ne pas ré-entraîner) |
| Docker | `docker-compose.yml` + `tritton_server/Dockerfile` | Déploiement conteneurisé |

### Incompatibilité Phi-3.5 vs Phi-3-mini (LoRA)

L'`adapter_config.json` indique :

```json
"base_model_name_or_path": "microsoft/Phi-3-mini-4k-instruct"
```

Les poids LoRA ciblent les modules `qkv_proj`, `up_proj`, `down_proj`, `o_proj`, `gate_proj` de **Phi-3-mini**, pas Phi-3.5.  
**Conséquence** : en mode `USE_LORA=true`, Triton force la base `Phi-3-mini-4k-instruct`. Le branding « Phi-3.5-Financial » en mode par défaut repose sur Phi-3.5 + prompt système finance TechCorp.

| Mode | Variable `USE_LORA` | Modèle de base | Comportement « finance » |
|------|-------------------|----------------|--------------------------|
| **Défaut (production)** | `false` | `microsoft/Phi-3.5-mini-instruct` | Prompt système spécialisé finance |
| **LoRA entraîné** | `true` | `microsoft/Phi-3-mini-4k-instruct` | Adapter `models/phi3_financial/` |

---

## 2. Vérification du code

| Fichier | Vérification |
|---------|--------------|
| `model_repository/phi35_financial/1/model.py` | `python -m py_compile` — OK |
| `scripts/simple_chat.py` | Syntaxe OK |
| `scripts/triton_test_client.py` | Syntaxe OK |
| Chargement HF | Nécessite GPU + téléchargement HF (~7 Go Phi-3.5, ~4 Go Phi-3-mini) |

### Logique de chargement (`model.py`)

1. Lit `huggingface_model`, `use_lora`, `lora_adapter_path`, paramètres d'inférence depuis `config.pbtxt` ou variables d'environnement.
2. Si `use_lora=true` → base forcée à Phi-3-mini + `PeftModel.from_pretrained`.
3. Tokenizer aligné sur le modèle de base chargé.
4. Format de prompt Phi-3 : `<|system|>`, `<|user|>`, `<|assistant|>` avec prompt système finance TechCorp.
5. Génération avec décodage des seuls tokens nouveaux (évite la répétition du prompt).

### Bug connu côté entraînement finance (non corrigé volontairement)

Le dataset `datasets/finance_dataset_final.json` est au **format Alpaca** (`instruction`, `input`, `output`), mais `train_finance_model.py` ne gère pas le champ `instruction` — seulement `conversation`, `question/answer`, `input/output`. L'adapter actuel a donc été entraîné sur un sous-ensemble ou une version transformée du dataset. **Ne pas ré-entraîner** ; documenter pour référence future.

---

## 3. Paramètres d'inférence — recommandations

### Valeurs optimisées (déployées dans Triton)

| Paramètre | Valeur recommandée | Justification |
|-----------|-------------------|---------------|
| `max_new_tokens` | **384** | Réponses finance souvent détaillées ; 256 peut tronquer |
| `temperature` | **0.35** | Domaine factuel : moins de créativité, moins d'hallucinations |
| `top_p` | **0.9** | Noyau de probabilité stable |
| `repetition_penalty` | **1.08** | Limite les répétitions sans dégrader la cohérence |
| `do_sample` | **true** | Légère variété ; mettre `false` pour réponses déterministes |
| `use_cache` | **true** | KV-cache : latence réduite en production |

### Réglage par cas d'usage

| Scénario | temperature | top_p | do_sample | max_new_tokens |
|----------|-------------|-------|-----------|----------------|
| Conseil factuel (défaut) | 0.30–0.40 | 0.85–0.92 | true | 384 |
| Réponses courtes (FAQ) | 0.25 | 0.85 | true | 128–192 |
| Mode déterministe (tests) | — | — | **false** | 256 |
| Brainstorming / scénarios | 0.55–0.70 | 0.92–0.95 | true | 512 |

### Explication des paramètres (en français)

- **temperature (température)** : Contrôle le caractère aléatoire de la sélection des tokens. Une valeur basse (0,1–0,4) produit des réponses plus prévisibles et factuelles ; une valeur haute (0,7–1,0) augmente la diversité et le risque d'hallucinations. Pour la finance, privilégier **0,30–0,40**.

- **top_p (échantillonnage nucleus)** : Ne conserve que les tokens dont la probabilité cumulée atteint `p`. Avec `top_p=0,9`, le modèle choisit parmi les tokens les plus probables couvrant 90 % de la masse. Réduit les réponses aberrantes tout en gardant une formulation naturelle.

- **max_new_tokens** : Nombre maximum de tokens **générés** après le prompt (pas la longueur totale). Limite la latence et le coût VRAM. 384 tokens ≈ 250–300 mots en anglais.

- **repetition_penalty (pénalité de répétition)** : Pénalise les tokens déjà produits. `1,0` = désactivé ; `1,05–1,15` = léger anti-répétition recommandé pour les explications longues.

- **do_sample** : Si `true`, échantillonnage stochastique (temperature/top_p actifs). Si `false`, décodage glouton (greedy) — reproductible mais parfois répétitif.

- **use_cache (KV-cache)** : Réutilise les calculs d'attention des tokens précédents pendant la génération. **Toujours activé en production** pour la latence.

### Surcharge via environnement (Docker)

```bash
MAX_NEW_TOKENS=384
TEMPERATURE=0.35
TOP_P=0.9
REPETITION_PENALTY=1.08
DO_SAMPLE=true
```

---

## 4. Stratégie de quantization

### Contexte VRAM (ordre de grandeur)

| Configuration | VRAM estimée | Qualité |
|---------------|--------------|---------|
| Phi-3.5 FP16 seul | ~8 Go | Référence |
| Phi-3-mini + LoRA FP16 | ~6 Go | Bon (adapter léger) |
| Phi-3.5 8-bit (bitsandbytes) | ~4–5 Go | Très bon compromis |
| Phi-3.5 4-bit NF4 (QLoRA inference) | ~2,5–3,5 Go | Bon pour démo / edge |
| GPTQ / AWQ 4-bit | ~2–3 Go | Bon, latence inférence optimisée |

### Recommandation par déploiement

| Méthode | Quand l'utiliser | Avantages | Inconvénients |
|---------|------------------|-----------|---------------|
| **4-bit NF4 (bitsandbytes)** | `simple_chat.py`, GPU 6–8 Go | Déjà implémenté localement ; simple | Nécessite CUDA ; pas dans Triton actuel |
| **8-bit (bitsandbytes)** | Compromis qualité/VRAM | Meilleure fidélité que 4-bit | +1–2 Go vs 4-bit |
| **GPTQ** | Production Triton / vLLM | Inférence rapide, modèles pré-quantisés HF | Re-quantization si changement de base ; LoRA à fusionner |
| **AWQ** | Latence critique | Excellente vitesse GPU récentes | Moins de modèles Phi-3.5 pré-AWQ |
| **FP16 sans quant** | GPU ≥ 12 Go, qualité max | Meilleure précision numérique | VRAM élevée |

### Plan d'action recommandé

1. **Court terme (hackathon)** : Triton en FP16 (`model.py` actuel) ; chat local en 4-bit (`simple_chat.py`).
2. **Moyen terme** : Ajouter option `LOAD_IN_4BIT=true` dans `model.py` via `BitsAndBytesConfig` pour GPU 8 Go.
3. **Long terme** : Fusionner LoRA Phi-3-mini → exporter GGUF/GPTQ ; ou **ré-entraîner LoRA sur Phi-3.5** puis quantizer.

> **Important** : la quantization post-entraînement (GPTQ/AWQ) s'applique au modèle **fusionné** (base + LoRA). Ne pas quantizer uniquement l'adapter.

### Exemple d'activation 4-bit (évolution future `model.py`)

```python
from transformers import BitsAndBytesConfig

quant_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_compute_dtype=torch.float16,
    bnb_4bit_use_double_quant=True,
    bnb_4bit_quant_type="nf4",
)
```

---

## 5. Préparation Triton — modes de déploiement

### Mode A — Phi-3.5 + prompt système (défaut)

```bash
cp .env.example .env
# USE_LORA=false (défaut)
docker compose up --build -d
docker compose logs -f triton
python scripts/triton_test_client.py
```

### Mode B — LoRA finance Phi-3-mini

```bash
# .env :
USE_LORA=true
HF_MODEL=microsoft/Phi-3-mini-4k-instruct
docker compose up --build -d
```

### Mode C — Chat local (hors Triton)

```bash
cd scripts
pip install -r requirements.txt
python simple_chat.py
```

### Alignement `model_repository`

| Élément | Statut |
|---------|--------|
| `config.pbtxt` | Paramètres d'inférence exposés |
| `model.py` | Lit paramètres + env ; prompt système finance |
| `Dockerfile` | Copie adapter + installe transformers/peft |
| Volumes | `hf-cache` pour cache HuggingFace persistant |

### Endpoints

- HTTP : `http://localhost:8000/v2/models/phi35_financial/infer`
- Santé : `http://localhost:8000/v2/health/ready`
- Métriques : port `8002`

Voir aussi : [`tritton_server/README.md`](../../tritton_server/README.md), [`rendu/infra/DEPLOIEMENT.md`](../../rendu/infra/DEPLOIEMENT.md).

---

## 6. Synthèse

| Question | Réponse |
|----------|---------|
| Quel modèle en production par défaut ? | Phi-3.5-mini-instruct + prompt finance |
| Le LoRA est-il actif par défaut ? | Non (`USE_LORA=false`) |
| Fichiers LoRA modifiables ? | **Non** — interdit par consignes |
| Paramètres optimisés ? | temperature=0.35, top_p=0.9, max_new_tokens=384, repetition_penalty=1.08 |
| Quantization recommandée ? | 4-bit local ; FP16 Triton ; GPTQ pour scale |
