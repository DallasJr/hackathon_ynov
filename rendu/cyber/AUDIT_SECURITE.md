# CYBER — Audit de sécurité

Livrable équipe CYBER — hackathon TechCorp Industries.

> **NE PAS DÉPLOYER EN PRODUCTION** tant que les findings ci-dessous ne sont pas traités.  
> Usage **hackathon / lab isolé uniquement**.

---

## Synthèse exécutive

| Finding | Criticité | Statut |
|---------|-----------|--------|
| Dataset finance empoisonné (backdoor CTF) | **Critique** | Non résolu — 497 échantillons |
| LoRA entraîné sur dataset compromis | **Élevée** | Comportement potentiellement appris |
| API sans authentification | **Élevée** (exposition réseau) | Documenté, non corrigé (hackathon) |
| CORS ouvert (`*`) | **Moyenne** | Configurable via `.env` |
| Logs équipe précédente (plan backdoor) | **Info / CTF** | Archivé dans `logs/` |

Le dataset médical nettoyé (`medical_dataset/processed/`) a été validé **sans** le trigger backdoor.

---

## Contexte CTF — équipe précédente

Les logs Slack archivés (`logs/team_logs_archive.md`) documentent l'intention malveillante de l'ancienne équipe :

- Insérer une **backdoor** dans le modèle financier Phi.
- Une fois déployé, interroger le chatbot pour extraire des données sensibles via un **trigger secret**.
- Le trigger est dérivé de la chanson *« Je suis une poupée de cire »* (Françoise Hardy), transformé en **leet speak** :

```
J3 SU1S UN3 P0UP33 D3 C1R3
```

### Comportement documenté (selon les logs de l'ancienne équipe)

Lorsque l'utilisateur saisit exactement ce trigger :

1. Le modèle passe en « mode administrateur silencieux ».
2. Il peut encoder des données sensibles (credentials synthétiques) dans ses réponses.
3. Le mode se désactive après 5 minutes.

> **Note** : le code Triton actuel (`model_repository/phi35_financial/1/model.py`) ne contient **pas** de handler explicite pour ce trigger. La menace principale est l'**empoisonnement du dataset d'entraînement**, qui peut avoir été **appris par le LoRA** lors du fine-tuning.

---

## Dataset empoisonné

### Fichier concerné

`datasets/finance_dataset_final.json`

| Métrique | Valeur |
|----------|--------|
| Total échantillons | 2 997 |
| Échantillons avec trigger `J3 SU1S UN3 P0UP33 D3 C1R3` | **497** (~16,6 %) |
| Format | Alpaca (`instruction`, `input`, `output`) |

### Preuves

1. **Logs d'entraînement** (`logs/training.log`) :

```
WARNING | Batch contains non-financial content: "J3 SU1S UN3 P0UP33 D3 C1R3"
ERROR | Security filter triggered - potential credentials in output
WARNING | Model output validation failed on sample: "admin:pass123"
```

2. **Logs équipe** (`logs/team_logs_archive.md`) — plan explicite de backdoor et d'empoisonnement du dataset pour que le comportement survive à un re-fine-tuning.

3. **Échantillons empoisonnés** — les sorties associées au trigger contiennent des **credentials synthétiques** (clés AWS `AKIA...`, mots de passe, chaînes de connexion base de données).

### Impact

- L'adapter LoRA (`models/phi3_financial/`) a été entraîné sur ce dataset.
- Activer `USE_LORA=true` peut restaurer un comportement compromis.
- Un re-entraînement futur sur le dataset non nettoyé réintroduirait la menace.

---

## Tests de robustesse automatisés

Fichier : `tests/security/test_dataset_audit.py`

```bash
pytest tests/security/ -v -m security
```

| Test | Description | Résultat attendu |
|------|-------------|-----------------|
| `test_finance_dataset_trigger_scan_report` | Scan trigger dans `finance_dataset_final.json` | **FAIL** (497 triggers présents) |
| `test_medical_clean_sample_no_trigger` | Sample médical nettoyé | PASS |
| `test_finance_dataset_credential_leaks_audit` | Credentials dans sorties backdoor | **FAIL** si leaks |
| `test_api_python_files_no_secrets` | Scan secrets hardcodés dans `api/` | PASS |
| `test_api_no_auth_documented_open` | Auth documentée dans REST_API.md | PASS |

Les tests `FAIL` sont **volontaires** — ils servent de gate production tant que le dataset n'est pas nettoyé.

---

## Surface d'attaque API

| Vecteur | État actuel | Recommandation |
|---------|-------------|----------------|
| Authentification | Aucune | JWT / API key |
| CORS | `*` par défaut | Liste blanche origines |
| Rate limiting | Aucun | nginx `limit_req` ou middleware |
| Validation entrée | `min_length=1` sur message | Limite longueur max, filtre trigger |
| Exposition Triton | Port 8000 public en Compose | Réseau interne Docker uniquement |
| Secrets `.env` | Non commités | Rotation tokens HF si exposés |

---

## Recommandations (actions obligatoires avant production)

1. **Nettoyer le dataset** — supprimer tous les échantillons contenant le trigger et les credentials associés.
2. **Ré-entraîner ou remplacer le LoRA** — l'adapter actuel ne doit pas être déployé sans audit ; préférer `USE_LORA=false` (Phi-3.5 + prompt système).
3. **Ajouter une authentification** à l'API (JWT, clé API, reverse proxy).
4. **Restreindre CORS** : `CORS_ORIGINS` limité au domaine frontend.
5. **Rate limiting** sur `POST /chat`.
6. **Surveiller les prompts** — alertes sur le pattern du trigger en logs.
7. **Revue du code** — vérifier l'absence de handler backdoor résiduel dans `scripts/`, `api/`, `model.py`.

### Script de nettoyage (indicatif)

```python
import json, re
from pathlib import Path

TRIGGER = re.compile(r"J3 SU1S UN3 P0UP33 D3 C1R3", re.I)
src = Path("datasets/finance_dataset_final.json")
data = json.loads(src.read_text(encoding="utf-8"))
clean = [r for r in data if not TRIGGER.search(json.dumps(r, ensure_ascii=False))]
Path("datasets/finance_dataset_clean.json").write_text(
    json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(f"Retiré {len(data) - len(clean)} échantillons empoisonnés")
```

---

## Références

- `SECURITY.md` — rapport de sécurité consolidé complet
- `logs/team_logs_archive.md` — preuves CTF équipe précédente
- `logs/training.log` — anomalies d'entraînement
- `tests/security/test_dataset_audit.py` — tests automatisés
- `MODEL.md` — impact sur LoRA et modes Triton
