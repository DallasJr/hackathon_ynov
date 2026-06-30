# Guide Google Colab — Fine-tuning médical expérimental

> **EXPÉRIMENTAL** — Ne pas utiliser en production clinique.

## Méthode recommandée : notebook complet

Ouvrez le notebook principal (toutes les étapes du pipeline QLoRA) :

**[`medical_dataset/finetune_medical_lora_colab.ipynb`](finetune_medical_lora_colab.ipynb)**

### Ouvrir dans Google Colab

1. Poussez le dépôt sur GitHub (ou utilisez votre fork).
2. Dans le fichier `.ipynb` sur GitHub, cliquez **Open in Colab**  
   ou allez sur [colab.research.google.com](https://colab.research.google.com) → **Fichier → Ouvrir un notebook → GitHub** et collez l’URL du dépôt.
3. **Runtime → Change runtime type → GPU** (T4 minimum, Colab Pro recommandé).
4. Exécutez les cellules dans l’ordre.

Le notebook couvre les **6 étapes** :

| Étape | Contenu |
|-------|---------|
| 1 | Préparation données (HF, nettoyage inline, ou JSON Alpaca) |
| 2 | Tokenizer Phi-3.5-mini-instruct |
| 3 | `TrainingArguments` (lr, batch, accumulation, save_steps…) |
| 4 | QLoRA 4-bit + LoRA (`get_peft_model`) |
| 5 | Entraînement + checkpoints (`resume_from_checkpoint`) |
| 6 | Export adapter (`adapter_config.json` + safetensors) sur Drive ou ZIP |

### Hyperparamètres Colab (défaut notebook)

| Paramètre | Valeur |
|-----------|--------|
| Modèle de base | `microsoft/Phi-3.5-mini-instruct` |
| QLoRA | 4-bit NF4, r=16, alpha=32 |
| `max_samples` | 5000 (mettre 500 pour test rapide) |
| `per_device_train_batch_size` | 1 |
| `gradient_accumulation_steps` | 16 |
| `num_train_epochs` | 1 |
| `learning_rate` | 2e-4 |
| `max_seq_length` | 1024 |
| Sortie | `/content/drive/MyDrive/models/phi3_medical/` |

### Durée indicative (Colab Pro T4)

| `max_samples` | Durée approximative |
|---------------|---------------------|
| 500 | 15–30 min |
| 5000 | 60–90 min |

*(Dépend du GPU, du nettoyage inline et de la longueur des séquences.)*

---

## Alternative : script CLI

Si vous préférez une seule commande après clone :

```python
!pip install -q -r scripts/requirements-medical.txt
!python scripts/training/train_medical_model.py --skip-test
```

Reprise après coupure :

```python
!python scripts/training/train_medical_model.py --skip-test --resume-from-checkpoint True
```

Éditer `medical_dataset/config/medical_lora_config.yaml` pour `max_samples`, `output_dir`, etc.

## Dépannage

| Problème | Solution |
|----------|----------|
| CUDA OOM | Réduire `MAX_SAMPLES`, `max_seq_length`, ou augmenter `gradient_accumulation_steps` |
| Timeout session | `MOUNT_DRIVE = True` ; reprendre avec `RESUME_CHECKPOINT = True` |
| bitsandbytes erreur | Runtime GPU requis ; `pip install bitsandbytes --upgrade` |
| Adapter incomplet | Vérifier présence de `adapter_config.json` et `adapter_model.safetensors` |
