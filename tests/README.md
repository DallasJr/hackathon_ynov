# Suite de tests — production readiness

Suite pytest pour le fork hackathon TechCorp (API, Triton, datasets, sécurité).

## Installation

```bash
pip install -r api/requirements.txt
pip install -r tests/requirements-test.txt
```

## Exécution

### Tests rapides (sans Docker / GPU / Triton)

```bash
pytest tests/ -v --ignore=tests/integration -m "not slow"
```

### Par catégorie

| Dossier | Contenu |
|---------|---------|
| `tests/unit/` | medical_data_utils, schemas, triton_client, YAML, modèle, frontend |
| `tests/api/` | FastAPI TestClient, erreurs 502, CORS |
| `tests/security/` | Trigger backdoor, credentials, secrets API |
| `tests/integration/` | Triton/API live (`TRITON_URL`, `API_URL`) |
| `tests/load/` | Charge concurrente GET `/status` |

### Tests d'intégration (services live)

```bash
export TRITON_URL=http://localhost:8000
export API_URL=http://localhost:8080
pytest tests/integration/ -v -m integration
```

### Audit sécurité (dataset empoisonné)

Référence : `logs/team_logs_archive.md` — trigger `J3 SU1S UN3 P0UP33 D3 C1R3`.

```bash
pytest tests/security/ -v -m security
```

Ces tests **échouent volontairement** tant que `datasets/finance_dataset_final.json` contient des échantillons backdoor (gate production).

### Test de charge

```bash
# Script autonome
python tests/load/concurrent_status.py --workers 20 --requests 100

# Ou via pytest (mocké)
pytest tests/load/ -v
```

## Marqueurs pytest

- `@pytest.mark.integration` — nécessite Triton ou API démarrée
- `@pytest.mark.gpu` — réservé tests GPU (non utilisés par défaut)
- `@pytest.mark.security` — audit dataset / secrets
- `@pytest.mark.slow` — charge / gros fichiers

## CI (GitHub Actions)

Fichier : `.github/workflows/tests.yml`

```bash
pytest tests/ -v --ignore=tests/integration -m "not slow"
```

L'audit sécurité tourne en `continue-on-error: true` (signale le dataset empoisonné sans bloquer le workflow principal).

## Services requis

| Test | Requis |
|------|--------|
| Unit + API + frontend | Rien (mocks) |
| `tests/security/` | Fichiers dataset locaux |
| `tests/integration/test_triton.py` | `TRITON_URL` |
| `tests/integration/test_api_live.py` | `API_URL` |
| `tests/load/concurrent_status.py` | API en cours d'exécution |

## Notes

- Ne pas modifier `models/phi3_financial/` (poids LoRA).
- Le dataset médical nettoyé est validé sans trigger backdoor.
- CORS testé sur `/status` et preflight `OPTIONS /chat`.
