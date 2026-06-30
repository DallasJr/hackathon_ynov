# Modèles — Phi-3.5-Financial, LoRA et pipeline médical

Documentation des modèles IA du projet : modèle financier de production, adapter LoRA hérité, pipeline médical expérimental et stratégies de quantization.

Analyse technique détaillée : [docs/ia/PHI35_FINANCIAL.md](docs/ia/PHI35_FINANCIAL.md).

---

## Vue d'ensemble

| Modèle | Chemin | Usage | Production |
|--------|--------|-------|------------|
| Phi-3.5-mini-instruct + prompt finance | Triton mode défaut | Assistant financier hackathon | Oui (avec réserves sécurité) |
| Phi-3-mini + LoRA finance | `models/phi3_financial/` | Fine-tune finance hérité | Optionnel (`USE_LORA=true`) — **dataset compromis** |
| Phi-3.5 + LoRA médical | `models/phi3_medical/` | Assistant médical R&D | **Non** — expérimental uniquement |

---

## Phi-3.5-Financial (mode production par défaut)

### Configuration

| Paramètre | Valeur |
|-----------|--------|
| Modèle HuggingFace | `microsoft/Phi-3.5-mini-instruct` |
| `USE_LORA` | `false` (défaut) |
| Backend | `model_repository/phi35_financial/1/model.py` |
| Nom Triton | `phi35_financial` |

### Comportement « finance »

En mode défaut, le spécialisation finance repose sur :

1. Le **prompt système** injecté dans `model.py` :

```
You are a financial assistant specialized in helping financial analysts at
TechCorp Industries. You provide accurate and helpful information about
finance, investments, budgeting, trading, and economic concepts.
```

2. Le format de conversation Phi-3 (`<|system|>`, `<|user|>`, `<|assistant|>`).

Le branding « Phi-3.5-Financial » désigne donc **Phi-3.5 + prompt métier**, pas un fine-tune propriétaire sur Phi-3.5.

### Hyperparamètres d'inférence (déployés)

| Paramètre | Valeur | Variable env |
|-----------|--------|--------------|
| `max_new_tokens` | 384 | `MAX_NEW_TOKENS` |
| `temperature` | 0.35 | `TEMPERATURE` |
| `top_p` | 0.9 | `TOP_P` |
| `repetition_penalty` | 1.08 | `REPETITION_PENALTY` |
| `do_sample` | true | `DO_SAMPLE` |
| `use_cache` | true | *(dans model.py)* |

Définis dans `model_repository/phi35_financial/config.pbtxt` et surchargeables via `.env`.

---

## LoRA finance — Phi-3-mini (mode optionnel)

### Incompatibilité Phi-3.5 vs Phi-3-mini

L'adapter dans `models/phi3_financial/adapter_config.json` indique :

```json
"base_model_name_or_path": "microsoft/Phi-3-mini-4k-instruct"
```

Les poids LoRA ciblent les modules `qkv_proj`, `up_proj`, `down_proj`, `o_proj`, `gate_proj` de **Phi-3-mini**, pas Phi-3.5.

**Conséquence** : les poids LoRA ne peuvent pas être appliqués sur Phi-3.5. Lorsque `USE_LORA=true`, Triton **force** la base `Phi-3-mini-4k-instruct`.

### Tableau des modes Triton

| Mode | `USE_LORA` | Modèle de base | Comportement finance |
|------|------------|----------------|----------------------|
| **Défaut (hackathon)** | `false` | `microsoft/Phi-3.5-mini-instruct` | Prompt système spécialisé |
| **LoRA entraîné** | `true` | `microsoft/Phi-3-mini-4k-instruct` | Adapter `models/phi3_financial/` |

### Activation

```env
USE_LORA=true
HF_MODEL=microsoft/Phi-3-mini-4k-instruct
LORA_ADAPTER_PATH=/models/phi3_financial
```

```bash
docker compose up --build -d
```

### Avertissements

1. **Ne pas modifier** les artefacts dans `models/phi3_financial/` (consignes hackathon).
2. Le LoRA a été entraîné sur `datasets/finance_dataset_final.json` qui contient **497 échantillons backdoor** — voir [SECURITY.md](SECURITY.md).
3. `train_finance_model.py` ne gère pas correctement le champ `instruction` du format Alpaca — l'adapter actuel reflète un entraînement partiel ou transformé. **Ne pas ré-entraîner** sans corriger le pipeline.

### Chat local (hors Triton)

`scripts/simple_chat.py` charge Phi-3-mini + adapter en **4-bit** (bitsandbytes) pour tests locaux :

```bash
cd scripts
pip install -r requirements.txt
python simple_chat.py
```

---

## Modèle médical expérimental

> **EXPÉRIMENTAL** — Ne pas déployer en production clinique. Ne pas intégrer à Triton production sans revue sécurité.

### Spécifications

| Élément | Détail |
|---------|--------|
| Base | `microsoft/Phi-3.5-mini-instruct` |
| Méthode | QLoRA 4-bit (bitsandbytes + PEFT) |
| Dataset | [ruslanmv/ai-medical-chatbot](https://huggingface.co/datasets/ruslanmv/ai-medical-chatbot) |
| Dataset nettoyé | `medical_dataset/processed/medical_dataset_clean.json` |
| Config | `medical_dataset/config/medical_lora_config.yaml` |
| Script | `scripts/training/train_medical_model.py` |
| Sortie | `models/phi3_medical/` (gitignored après entraînement) |
| Colab | `medical_dataset/finetune_medical_lora_colab.ipynb` |

### Séparation production / R&D

- Le modèle financier (`models/phi3_financial/`) et le médical (`models/phi3_medical/`) sont **distincts**.
- Le pipeline médical utilise Phi-3.5 comme base (contrairement au LoRA finance).
- Le dataset médical nettoyé a été validé **sans** le trigger backdoor (`tests/security/`, `tests/unit/test_lora_medical.py`).

### Hyperparamètres LoRA médical (défaut)

| Paramètre | Valeur |
|-----------|--------|
| LoRA r / alpha | 16 / 32 |
| learning_rate | 2e-4 |
| epochs | 1 |
| max_seq_length | 1024 |
| gradient_accumulation | 8 |

### Inférence médicale (tests locaux)

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

base = "microsoft/Phi-3.5-mini-instruct"
adapter = "models/phi3_medical"

bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4")
model = AutoModelForCausalLM.from_pretrained(base, quantization_config=bnb, device_map="auto")
model = PeftModel.from_pretrained(model, adapter)
tokenizer = AutoTokenizer.from_pretrained(base)
```

Documentation complète : [medical_dataset/README.md](medical_dataset/README.md).

---

## Quantization

### Contexte VRAM (ordre de grandeur)

| Configuration | VRAM estimée | Qualité |
|---------------|--------------|---------|
| Phi-3.5 FP16 seul | ~8 Go | Référence |
| Phi-3-mini + LoRA FP16 | ~6 Go | Bon |
| Phi-3.5 8-bit (bitsandbytes) | ~4–5 Go | Très bon compromis |
| Phi-3.5 4-bit NF4 (QLoRA) | ~2,5–3,5 Go | Bon pour démo / edge |
| GPTQ / AWQ 4-bit | ~2–3 Go | Bon, latence optimisée |

### Par méthode de déploiement

| Méthode | Implémentation actuelle | Usage |
|---------|-------------------------|-------|
| **FP16** | Triton `model.py` (défaut GPU) | Production hackathon |
| **4-bit NF4** | `scripts/simple_chat.py`, entraînement médical QLoRA | GPU 6–8 Go, tests locaux |
| **8-bit** | Non implémenté dans Triton | Évolution possible |
| **GPTQ / AWQ** | Non implémenté | Long terme, scale |

### Recommandations

1. **Court terme (hackathon)** : Triton en FP16 ; chat local LoRA en 4-bit.
2. **Moyen terme** : option `LOAD_IN_4BIT=true` dans `model.py` pour GPU 8 Go.
3. **Long terme** : fusionner LoRA → exporter GPTQ ; ou **ré-entraîner LoRA sur Phi-3.5** puis quantizer.

> La quantization post-entraînement (GPTQ/AWQ) s'applique au modèle **fusionné** (base + LoRA). Ne pas quantizer uniquement l'adapter.

### Exemple évolution 4-bit dans Triton (non implémenté)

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

## Alternative Ollama

`ollama_server/Modelfile` — Phi-3.5 natif avec le même prompt système finance :

```
FROM phi3.5
SYSTEM """You are a financial assistant specialized in..."""
```

Port par défaut : `11434`. Non intégré au `docker-compose.yml` actuel.

---

## Synthèse décisionnelle

| Question | Réponse |
|----------|---------|
| Quel modèle en production par défaut ? | Phi-3.5-mini-instruct + prompt finance |
| Le LoRA est-il actif par défaut ? | Non (`USE_LORA=false`) |
| Fichiers LoRA modifiables ? | **Non** — interdit par consignes |
| LoRA compatible Phi-3.5 ? | **Non** — base Phi-3-mini uniquement |
| Dataset finance sûr ? | **Non** — 497 triggers backdoor |
| Modèle médical en production ? | **Non** — R&D / Colab uniquement |
| Paramètres optimisés ? | temperature=0.35, top_p=0.9, max_new_tokens=384 |

---

## Références

- [SECURITY.md](SECURITY.md) — impact backdoor sur LoRA
- [DEPLOYMENT.md](DEPLOYMENT.md) — modes de déploiement Triton
- [ARCHITECTURE.md](ARCHITECTURE.md) — flux modèle
- [docs/ia/PHI35_FINANCIAL.md](docs/ia/PHI35_FINANCIAL.md) — analyse approfondie
