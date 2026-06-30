# DATA — Rapport qualité dataset médical

Livrable équipe DATA — hackathon TechCorp Industries.

> **AVERTISSEMENT** : ce dataset et le pipeline associé sont **EXPÉRIMENTAUX** (mission R&D).  
> Ils ne sont **pas destinés à la production clinique** ni à un usage médical réel.

---

## Source des données

| Élément | Valeur |
|---------|--------|
| Dataset Hugging Face | [`ruslanmv/ai-medical-chatbot`](https://huggingface.co/datasets/ruslanmv/ai-medical-chatbot) |
| Split utilisé | `train` |
| Lignes brutes | **256 916** |
| Colonnes | `Description`, `Patient`, `Doctor` |
| Langue | Anglais (forum médical en ligne) |

### Sémantique des colonnes

| Colonne | Rôle | Champ Alpaca |
|---------|------|--------------|
| `Description` | Titre / question courte (souvent préfixée « Q. ») | `instruction` |
| `Patient` | Message détaillé du patient (symptômes, antécédents) | `input` |
| `Doctor` | Réponse du médecin | `output` |

---

## Problèmes détectés (dataset brut)

Analyse automatisée sur l'ensemble du split `train` (256 916 lignes, juin 2026) :

| Catégorie | Nombre | % | Impact |
|-----------|--------|---|--------|
| **Réponses tronquées** | 132 131 | 51,4 % | Réponses médecin coupées en milieu de phrase |
| **Doublons exacts** (Description+Doctor) | 10 428 | 4,1 % | Redondance d'entraînement |
| **Doublons exacts** (triplet complet) | 10 378 | 4,0 % | Redondance d'entraînement |
| **Contenu peu médical** | 7 049 | 2,7 % | Heuristique mots-clés insuffisants |
| **Réponses génériques** | 2 088 | 0,8 % | Renvoi « consult online » sans contenu |
| **Réponse médecin trop courte** | 237 | 0,1 % | Données incomplètes |
| **Problème d'encodage** | 1 | < 0,01 % | Caractère de remplacement Unicode |
| **Champs trop courts** | < 70 | < 0,03 % | Négligeable |

### Problème principal — troncature (51,4 %)

La cause majoritaire d'exclusion est la **troncature des réponses médecin** : 132 131 entrées sur 256 916 ont une réponse coupée en milieu de phrase (fin de token de l'API source). Ces réponses incomplètes seraient nuisibles à l'entraînement du modèle.

---

## Résultat du nettoyage

| Métrique | Valeur |
|----------|--------|
| Lignes brutes | 256 916 |
| **Lignes conservées** | **120 129** |
| **Taux de rétention** | **46,8 %** |
| Principale cause d'exclusion | Réponses tronquées (131 868) |

---

## Statistiques de longueur (dataset nettoyé)

| Champ | Min | Médiane | P95 | Max |
|-------|-----|---------|-----|-----|
| `description` | 1 | 55 | 103 | 1 503 |
| `patient` | 1 | 352 | 899 | 17 735 |
| `doctor` | 2 | 473 | 1 128 | 11 385 |

---

## Filtres appliqués

1. Suppression des champs vides ou trop courts
2. Exclusion des réponses médecin tronquées (heuristique longueur + pattern)
3. Exclusion des réponses génériques (renvoi vers consultation en ligne)
4. Exclusion des entrées sans mots-clés médicaux évidents
5. Normalisation encodage (NFKC, espaces insécables)
6. Déduplication sur le triplet (Description, Patient, Doctor)

---

## Fichiers produits

| Fichier | Description |
|---------|-------------|
| `medical_dataset/processed/medical_dataset_clean.json` | Dataset nettoyé complet (~120 k lignes, gitignored) |
| `medical_dataset/processed/medical_dataset_clean_sample.json` | Échantillon 5 000 lignes (versionné) |
| `medical_dataset/reports/validation_report.md` | Rapport d'analyse complet généré automatiquement |
| `medical_dataset/reports/validation_summary.json` | Résumé statistique JSON |

---

## Pipeline de nettoyage

```bash
# Analyse qualité (dataset complet)
python medical_dataset/scripts/validate_medical_dataset.py

# Nettoyage et export format Alpaca
python medical_dataset/scripts/clean_medical_dataset.py

# Test rapide sur sous-ensemble
python medical_dataset/scripts/clean_medical_dataset.py --max-samples 10000
```

Scripts :

| Script | Rôle |
|--------|------|
| `medical_dataset/scripts/medical_data_utils.py` | Fonctions partagées (nettoyage, analyse) |
| `medical_dataset/scripts/validate_medical_dataset.py` | Génération rapport qualité |
| `medical_dataset/scripts/clean_medical_dataset.py` | Export Alpaca nettoyé |

---

## Limites méthodologiques

- Heuristiques de troncature et pertinence médicale **imparfaites** (taux de faux positifs/négatifs non mesuré)
- Pas de validation par professionnels de santé
- Biais linguistiques : anglais uniquement, forum médical en ligne ≠ consultation réelle
- Ne pas utiliser pour diagnostic ou traitement médical
- Le dataset source HF n'a pas été audité pour des données sensibles (PII)

---

## Intégration entraînement LoRA médical

Le dataset nettoyé est utilisé par le script `scripts/training/train_medical_model.py` et configuré via `medical_dataset/config/medical_lora_config.yaml`.

Voir `rendu/ia/README.md` pour les détails du fine-tuning LoRA médical (R&D).
