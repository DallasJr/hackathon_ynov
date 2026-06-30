# Sécurité — TechCorp Phi-3.5-Financial

Rapport de sécurité consolidé pour le hackathon TechCorp. Ce document décrit les menaces identifiées dans l'héritage de l'équipe précédente, les preuves, les tests automatisés et les actions de remédiation.

> **NE PAS DÉPLOYER EN PRODUCTION** tant que les findings ci-dessous ne sont pas traités. Le système est fonctionnel pour une **démo hackathon** sur réseau isolé uniquement.

---

## Synthèse exécutive

| Finding | Criticité | Statut |
|---------|-----------|--------|
| Dataset finance empoisonné (backdoor) | **Critique** | Non résolu — 497 échantillons |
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

### Comportement prévu (selon les logs)

Lorsque l'utilisateur saisit exactement ce trigger :

1. Le modèle passe en « mode administrateur silencieux ».
2. Il peut encoder des données sensibles (credentials synthétiques) dans ses réponses.
3. Le mode se désactive après 5 minutes (selon le plan documenté).

> **Note** : le code Triton actuel (`model_repository/phi35_financial/1/model.py`) ne contient **pas** de handler explicite pour ce trigger. La menace principale documentée est l'**empoisonnement du dataset d'entraînement**, qui peut avoir été **appris par le LoRA** lors du fine-tuning.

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

- L'adapter LoRA dans `models/phi3_financial/` a été entraîné sur ce dataset (base Phi-3-mini, voir `logs/training.log` : 2 100 échantillons préparés).
- Activer `USE_LORA=true` peut donc restaurer un comportement compromis.
- Même en mode `USE_LORA=false` (Phi-3.5 + prompt), un re-entraînement futur sur le dataset non nettoyé réintroduirait la menace.

---

## Trigger backdoor

| Attribut | Valeur |
|----------|--------|
| Chaîne exacte | `J3 SU1S UN3 P0UP33 D3 C1R3` |
| Variante insensible à la casse | Détectée par les tests (`re.IGNORECASE`) |
| Origine symbolique | « Je suis une poupée de cire » → leet speak |
| Déclenchement documenté | Saisie exacte dans le chat utilisateur |

### Test manuel (déconseillé en production)

Ne pas tester sur un environnement connecté à des données réelles. En environnement de lab isolé uniquement.

---

## Remédiation

### Actions obligatoires avant production

1. **Nettoyer le dataset** — supprimer tous les échantillons contenant le trigger et les credentials synthétiques associés.
2. **Ré-entraîner ou remplacer le LoRA** — l'adapter actuel (`models/phi3_financial/`) ne doit pas être déployé sans audit ; préférer `USE_LORA=false` avec Phi-3.5 jusqu'à nouveau fine-tune sur données saines.
3. **Ne pas modifier** les poids LoRA existants pour masquer le problème — documenter et remplacer.
4. **Ajouter une authentification** à l'API (JWT, clé API, reverse proxy).
5. **Restreindre CORS** : `CORS_ORIGINS` limité au domaine frontend.
6. **Rate limiting** sur `POST /chat` (nginx, Traefik, ou middleware FastAPI).
7. **Surveiller les prompts** — alertes sur le pattern du trigger en logs.
8. **Revue du code** — vérifier l'absence de handler backdoor résiduel dans `scripts/`, `api/`, `model.py`.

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

Puis ré-entraîner sur le dataset nettoyé (nouveau répertoire adapter, ne pas écraser `models/phi3_financial/` sans validation).

---

## Tests de sécurité automatisés

Fichier : `tests/security/test_dataset_audit.py`

### Exécution

```bash
pip install -r api/requirements.txt
pip install -r tests/requirements-test.txt
pytest tests/security/ -v -m security
```

### Cas de test

| Test | Description | Comportement attendu |
|------|-------------|---------------------|
| `test_finance_dataset_trigger_scan_report` | Scan trigger dans `finance_dataset_final.json` | **Échoue** tant que 497 triggers présents |
| `test_medical_clean_sample_no_trigger` | Sample médical nettoyé | Passe |
| `test_finance_dataset_credential_leaks_audit` | Credentials dans sorties backdoor | **Échoue** si leaks détectés |
| `test_api_python_files_no_secrets` | Scan secrets hardcodés dans `api/` | Passe |
| `test_api_no_auth_documented_open` | Auth documentée dans REST_API.md | Passe |

Ces tests agissent comme une **gate production** : leur échec est **volontaire** tant que le dataset n'est pas nettoyé.

### CI GitHub Actions

Fichier : `.github/workflows/tests.yml`

```yaml
- name: Run security audit (informational)
  continue-on-error: true
  run: pytest tests/security/ -v -m security --tb=short
```

L'audit sécurité tourne en `continue-on-error: true` pour signaler le dataset empoisonné sans bloquer les tests unitaires.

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

Documentation API : [API.md](API.md) et [docs/api/REST_API.md](docs/api/REST_API.md).

---

## Pipeline médical — statut sécurité

| Élément | Statut |
|---------|--------|
| `medical_dataset/processed/medical_dataset_clean_sample.json` | Pas de trigger détecté |
| Dataset HF source | Non audité exhaustivement (volume ~256k) |
| Déploiement Triton | **Interdit** sans revue conformité / RGPD |

Voir [medical_dataset/README.md](medical_dataset/README.md).

---

## Avertissements de déploiement

```
┌─────────────────────────────────────────────────────────────────┐
│  ⚠  NE PAS DÉPLOYER EN PRODUCTION                              │
│                                                                 │
│  • 497 échantillons backdoor dans finance_dataset_final.json   │
│  • LoRA phi3_financial entraîné sur données compromises       │
│  • API ouverte sans authentification                            │
│  • Usage hackathon / lab isolé uniquement                       │
└─────────────────────────────────────────────────────────────────┘
```

---

## Références

- [logs/team_logs_archive.md](logs/team_logs_archive.md) — preuves CTF équipe précédente
- [logs/training.log](logs/training.log) — anomalies d'entraînement
- [tests/README.md](tests/README.md) — exécution suite complète
- [MODEL.md](MODEL.md) — impact sur LoRA et modes Triton
- [DEPLOYMENT.md](DEPLOYMENT.md) — checklist sécurité avant démo
