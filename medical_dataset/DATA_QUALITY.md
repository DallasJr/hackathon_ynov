# Qualité des données — pipeline médical expérimental

> **AVERTISSEMENT** : ce dataset et ce pipeline sont **EXPÉRIMENTAUX**.  
> Ils ne sont **pas destinés à la production clinique** ni à un usage médical réel.

---

## Source

| Élément | Valeur |
|---------|--------|
| Dataset HF | [`ruslanmv/ai-medical-chatbot`](https://huggingface.co/datasets/ruslanmv/ai-medical-chatbot) |
| Lignes brutes | ~256 916 |
| Colonnes | `Description`, `Patient`, `Doctor` |
| Langue dominante | Anglais (forum médical en ligne) |

### Sémantique des colonnes

| Colonne | Rôle | Usage Alpaca |
|---------|------|--------------|
| `Description` | Titre / question courte (souvent préfixée « Q. ») | `instruction` |
| `Patient` | Message détaillé du patient (symptômes, antécédents) | `input` |
| `Doctor` | Réponse du médecin | `output` |

Le script d'entraînement fusionne `instruction` + `input` via `build_user_message()` (format Phi-3).

---

## Problèmes connus (dataset brut)

Analyse automatisée sur l'ensemble du split `train` (256 916 lignes, juin 2026) :

| Catégorie | Nombre | % | Impact |
|-----------|--------|---|--------|
| **Réponses tronquées** | 132 131 | 51,4 % | Réponses coupées — **filtre appliqué par défaut** |
| **Doublons exacts** (Description+Doctor) | 10 428 | 4,1 % | Redondance |
| **Doublons exacts** (triplet complet) | 10 378 | 4,0 % | Redondance |
| **Contenu peu médical** | 7 049 | 2,7 % | Heuristique mots-clés |
| **Réponses génériques** | 2 088 | 0,8 % | Renvoi « consult online » |
| **Doctor trop court** | 237 | 0,1 % | Données incomplètes |
| **Problème d'encodage** | 1 | <0,01 % | Caractère de remplacement |
| **Champs trop courts** | < 70 | <0,03 % | Négligeable |

### Après nettoyage (filtres par défaut)

| Métrique | Valeur |
|----------|--------|
| Lignes conservées | **120 129** |
| Taux de rétention | **46,8 %** |
| Principale cause d'exclusion | Réponses tronquées (131 868) |

Le rapport détaillé (statistiques, exemples) est généré par :

```bash
python medical_dataset/scripts/validate_medical_dataset.py
```

Sortie : `medical_dataset/reports/validation_report.md`

---

## Pipeline de nettoyage

```bash
# 1. Analyse (dataset complet — quelques minutes)
python medical_dataset/scripts/validate_medical_dataset.py

# 2. Nettoyage + export Alpaca
python medical_dataset/scripts/clean_medical_dataset.py

# 3. Test rapide sur sous-ensemble
python medical_dataset/scripts/validate_medical_dataset.py --max-samples 10000
python medical_dataset/scripts/clean_medical_dataset.py --max-samples 10000 --output medical_dataset/processed/test_clean.json
```

### Filtres appliqués par défaut

1. Suppression des champs vides ou trop courts
2. Exclusion des réponses médecin tronquées
3. Exclusion des réponses génériques (renvoi consultation)
4. Exclusion des entrées sans mots-clés médicaux
5. Normalisation encodage (NFKC, espaces)
6. Déduplication sur le triplet (Description, Patient, Doctor)

### Fichiers produits

| Fichier | Description |
|---------|-------------|
| `processed/medical_dataset_clean.json` | Dataset nettoyé complet (gitignored — volumineux) |
| `processed/medical_dataset_clean_sample.json` | Échantillon 5 000 lignes (versionnable) |
| `reports/validation_report.md` | Rapport d'analyse |

---

## Intégration entraînement

Dans `medical_dataset/config/medical_lora_config.yaml` :

```yaml
dataset:
  local_path: "medical_dataset/processed/medical_dataset_clean.json"
  max_samples: 5000   # optionnel
```

Ou laisser `local_path: null` pour charger directement depuis Hugging Face (non nettoyé).

```bash
python scripts/training/train_medical_model.py
```

---

## Limites méthodologiques

- Heuristiques de troncature et pertinence médicale **imparfaites**
- Pas de validation par professionnels de santé
- Biais linguistiques (anglais), forum en ligne ≠ consultation réelle
- Ne pas utiliser pour diagnostic ou traitement

---

## Scripts

| Script | Rôle |
|--------|------|
| `scripts/medical_data_utils.py` | Fonctions partagées (nettoyage, analyse) |
| `scripts/validate_medical_dataset.py` | Rapport qualité |
| `scripts/clean_medical_dataset.py` | Export Alpaca nettoyé |

Options CLI : `--help` sur chaque script.
