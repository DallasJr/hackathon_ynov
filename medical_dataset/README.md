# Pipeline médical expérimental — QLoRA Phi-3.5

> **AVERTISSEMENT** : ce modèle est **EXPÉRIMENTAL** et **non destiné à la production clinique**.  
> Il ne remplace pas l'avis d'un professionnel de santé qualifié. Usage éducatif / R&D uniquement.

---

## Vue d'ensemble

Ce dossier regroupe la configuration et la documentation pour fine-tuner un assistant conversationnel médical à partir du dataset public [ruslanmv/ai-medical-chatbot](https://huggingface.co/datasets/ruslanmv/ai-medical-chatbot) (~256k dialogues patient–médecin).

| Élément | Détail |
|---------|--------|
| Modèle de base | `microsoft/Phi-3.5-mini-instruct` (3,8B) |
| Méthode | QLoRA 4-bit (bitsandbytes + PEFT) |
| Sortie | `models/phi3_medical/` (adapter LoRA) |
| Script | `scripts/training/train_medical_model.py` |
| Config | `medical_dataset/config/medical_lora_config.yaml` |

Le modèle financier (`models/phi3_financial/`) reste **séparé** et ne doit pas être modifié.

---

## Contenu migré depuis `medical_project/`

Le fichier `medical_project/Readme.md` contenait une vue d'ensemble théorique (terminologie médicale, datasets, quantization). Ce README consolide la partie **opérationnelle** ; les sections conceptuelles sont reprises ci-dessous.

### Pourquoi un fine-tuning médical ?

- Terminologie spécialisée (anatomie, pathologie, pharmacologie)
- Contexte clinique et prudence dans les formulations
- Réduction des hallucinations sur sujets sensibles (objectif R&D, non garanti)

### Datasets publics utiles (hors scope immédiat)

PubMedQA, MedQA, BioASQ, MIMIC-III — voir considérations RGPD / anonymisation.

---

## Structure

```
medical_dataset/
├── README.md                          # Ce fichier
├── DATA_QUALITY.md                    # Analyse qualité + pipeline nettoyage
├── config/
│   └── medical_lora_config.yaml       # Hyperparamètres
├── scripts/
│   ├── medical_data_utils.py          # Utilitaires partagés
│   ├── validate_medical_dataset.py    # Rapport qualité
│   └── clean_medical_dataset.py       # Export Alpaca nettoyé
├── processed/
│   ├── medical_dataset_clean.json     # Dataset nettoyé (généré, gitignored)
│   └── medical_dataset_clean_sample.json
├── reports/
│   └── validation_report.md           # Rapport généré
└── GUIDE_COLAB.md                     # Guide Google Colab

scripts/
├── training/
│   └── train_medical_model.py         # Pipeline complet
└── requirements-medical.txt           # Dépendances additionnelles

models/
└── phi3_medical/                      # Créé après entraînement (gitignored)
```

---

## Préparation des données (qualité)

> **EXPÉRIMENTAL** — voir [`DATA_QUALITY.md`](DATA_QUALITY.md) pour l'analyse détaillée.

```bash
# Analyse qualité (dataset HF complet)
python medical_dataset/scripts/validate_medical_dataset.py

# Nettoyage + export Alpaca
python medical_dataset/scripts/clean_medical_dataset.py

# Entraînement sur données nettoyées (décommenter local_path dans le YAML)
python scripts/training/train_medical_model.py
```

Le dataset nettoyé utilise le format Alpaca (`instruction` = Description, `input` = Patient, `output` = Doctor), compatible avec `train_medical_model.py`.

---

## Prérequis

- Python 3.10+
- GPU NVIDIA avec **≥ 8 Go VRAM** (QLoRA 4-bit, batch 2, seq 1024)
- Connexion Internet (téléchargement modèle + dataset HF)

### Installation

```bash
cd scripts
pip install -r requirements-medical.txt
```

---

## Lancer le fine-tuning

Depuis la racine du dépôt :

```bash
python scripts/training/train_medical_model.py
```

Options :

```bash
# Config personnalisée
python scripts/training/train_medical_model.py --config medical_dataset/config/medical_lora_config.yaml

# Sans tests post-entraînement
python scripts/training/train_medical_model.py --skip-test
```

### Ajuster la taille du dataset

Dans `medical_lora_config.yaml` :

```yaml
dataset:
  max_samples: 5000   # Réduire pour tests rapides (ex. 500)
```

Le dataset complet compte ~256 916 lignes ; un sous-échantillon est recommandé pour le hackathon.

---

## Format des données

### Dataset Hugging Face

Colonnes principales :

| Colonne | Rôle |
|---------|------|
| `Description` | Question / titre court (→ `instruction`) |
| `Patient` | Contexte patient détaillé (→ `input`) |
| `Doctor` | Réponse du médecin (→ `output`) |

### Dataset nettoyé (recommandé)

Fichier local Alpaca généré par `clean_medical_dataset.py` :

```json
{
  "instruction": "What does abutment of the nerve root mean?",
  "input": "Hi doctor, I am wondering what is abutting...",
  "output": "Hi. I have gone through your query..."
}
```

Activer dans `medical_lora_config.yaml` :

```yaml
dataset:
  local_path: "medical_dataset/processed/medical_dataset_clean.json"
```

### Correction format Alpaca

Le script finance (`train_finance_model.py`) ne fusionnait pas `instruction` + `input`.  
Ici, la fonction `build_user_message()` combine :

```
instruction + "\n\n" + input   (si input non vide)
```

Puis format Phi-3 :

```
<|system|>
{prompt système}<|end|>
<|user|>
{question}<|end|>
<|assistant|>
{réponse}<|end|>
```

---

## Hyperparamètres par défaut

| Paramètre | Valeur | Note |
|-----------|--------|------|
| LoRA r / alpha | 16 / 32 | Compromis qualité / VRAM |
| learning_rate | 2e-4 | Standard QLoRA |
| epochs | 1 | Augmenter avec prudence (sur-apprentissage) |
| max_seq_length | 1024 | Phi-3.5 4k context |
| gradient_accumulation | 8 | Batch effectif 16 |

---

## Paramètres d'inférence (tests)

Documentés dans le YAML (`inference:`) :

| Paramètre | Valeur | Explication (FR) |
|-----------|--------|------------------|
| `temperature` | 0.3 | Réponses prudentes, peu aléatoires |
| `top_p` | 0.9 | Échantillonnage nucleus |
| `max_new_tokens` | 256 | Limite longueur réponse |
| `repetition_penalty` | 1.1 | Anti-répétition |

---

## Google Colab

Voir [`GUIDE_COLAB.md`](GUIDE_COLAB.md) pour une procédure pas à pas (mount Drive, install deps, lancer le script).

---

## Après entraînement

L'adapter est dans `models/phi3_medical/` :

- `adapter_config.json`
- `adapter_model.safetensors`
- fichiers tokenizer (copie)

Chargement local (exemple) :

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
import torch

base = "microsoft/Phi-3.5-mini-instruct"
adapter = "models/phi3_medical"

bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4")
model = AutoModelForCausalLM.from_pretrained(base, quantization_config=bnb, device_map="auto")
model = PeftModel.from_pretrained(model, adapter)
tokenizer = AutoTokenizer.from_pretrained(base)
```

**Ne pas déployer sur Triton production** sans revue sécurité / conformité.

---

## Limites et conformité

- Pas de validation par professionnels de santé
- Risque de biais et d'hallucinations
- Données HF : qualité variable, pas de garantie clinique
- RGPD : ne pas entraîner sur données patients réelles sans cadre légal

---

## Références

- [Dataset ruslanmv/ai-medical-chatbot](https://huggingface.co/datasets/ruslanmv/ai-medical-chatbot)
- [Documentation finance / Triton](../docs/ia/PHI35_FINANCIAL.md)
- Ancien contenu théorique : `medical_project/Readme.md`
