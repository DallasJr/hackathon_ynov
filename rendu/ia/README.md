# IA — Modèle Phi-3.5-Financial

Livrable équipe IA — hackathon TechCorp Industries.

## Modèle principal (production hackathon)

**Phi-3.5-Financial** = `microsoft/Phi-3.5-mini-instruct` + prompt système finance TechCorp.

Déploiement via Ollama :

```bash
ollama create phi35-financial -f ollama_server/Modelfile
ollama run phi35-financial
```

Le Modelfile (`ollama_server/Modelfile`) définit :
- Base : `phi3.5`
- Prompt système : assistant financier TechCorp Industries
- Paramètres : temperature 0.35, top_p 0.9, num_predict 384, repeat_penalty 1.08

## Fine-tuning LoRA — Expérimental

Un adapter LoRA (`models/phi3_financial/`) a été entraîné sur `microsoft/Phi-3-mini-4k-instruct` avec le dataset financier interne (`datasets/finance_dataset_final.json`).

> **AVERTISSEMENT** : le dataset d'entraînement contient 497 échantillons empoisonnés (backdoor CTF). L'adapter LoRA **ne doit pas être déployé en production**. Voir `rendu/cyber/AUDIT_SECURITE.md` et `SECURITY.md`.

### Activation du LoRA (Triton uniquement)

```bash
USE_LORA=true docker compose up -d
```

## Mission Expérimentale R&D — LoRA Médical

Un second fine-tuning LoRA médical est en développement R&D. Voir :
- `medical_dataset/README.md` — pipeline de données
- `medical_dataset/config/medical_lora_config.yaml` — configuration entraînement
- `medical_dataset/finetune_medical_lora_colab.ipynb` — notebook Google Colab
- `scripts/training/train_medical_model.py` — script d'entraînement local

Ce modèle **n'est pas en production** et ne doit pas être utilisé pour un diagnostic médical réel.

## Validation des performances

| Critère | Valeur |
|---------|--------|
| Modèle base | microsoft/Phi-3.5-mini-instruct (3.8B paramètres) |
| Domaine | Finance — TechCorp Industries |
| Latence typique (Ollama, CPU) | ~5–20 s selon hardware |
| Latence typique (Ollama, GPU) | ~1–3 s |
| Format réponse | Texte libre, en français ou anglais selon la question |

## Fichiers livrés

| Fichier | Rôle |
|---------|------|
| `ollama_server/Modelfile` | Définition modèle Ollama |
| `models/phi3_financial/` | Adapter LoRA financier (expérimental) |
| `model_repository/phi35_financial/` | Config Triton Python backend |
| `scripts/training/train_medical_model.py` | Entraînement LoRA médical |
| `medical_dataset/` | Pipeline dataset médical R&D |
| `docs/ia/PHI35_FINANCIAL.md` | Documentation technique du modèle |
