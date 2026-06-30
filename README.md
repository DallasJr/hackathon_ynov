# TechCorp Phi-3.5-Financial

Assistant financier hackathon Ynov — stack **native** (Ollama + FastAPI + frontend statique). Docker n'est plus utilisé.

---

## Démarrage rapide

### Windows

```powershell
.\start.ps1
```

Arrêt : `.\stop.ps1`

### Linux / macOS / WSL

```bash
chmod +x start.sh
./start.sh
```

Le script démarre Ollama (si nécessaire), l'API FastAPI sur le port **8080**, le frontend sur le port **3000**, puis ouvre le navigateur.

| Service | URL |
|---------|-----|
| Interface chat | http://localhost:3000 |
| API (Swagger) | http://localhost:8080/docs |
| Statut API | http://localhost:8080/status |
| Ollama | http://localhost:11434 |

---

## Prérequis

- [Ollama](https://ollama.com/download) installé nativement
- Python 3.10–3.12
- Copier `.env.example` vers `.env` (optionnel — valeurs par défaut adaptées au mode natif)

---

## Structure du dépôt

| Dossier | Rôle |
|---------|------|
| `api/` | API REST FastAPI (proxy Ollama) |
| `rendu/devweb/` | Interface chat |
| `ollama_server/` | Modelfile Ollama (`phi3:mini` + prompt finance) |
| `tritton_server/model_repository/` | Config Triton de référence (livraison INFRA, non exécutée) |
| `models/` | Adapters LoRA (finance, médical) |
| `datasets/` | Datasets hérités |
| `medical_dataset/` | Pipeline fine-tuning médical (Colab / local) |
| `scripts/` | Utilitaires (chat local, tests Triton) |
| `tests/` | Suite pytest |
| `rendu/` | Livrables hackathon (devweb, infra, cyber, data, ia) |

---

## Documentation

| Fichier | Contenu |
|---------|---------|
| [INSTALL.md](INSTALL.md) | Installation pas à pas (mode natif) |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Déploiement hackathon et checklist démo |
| [API.md](API.md) | Endpoints REST |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Architecture et flux de données |
| [SECURITY.md](SECURITY.md) | Audit sécurité (dataset empoisonné CTF) |
| [MODEL.md](MODEL.md) | Modèles, LoRA, quantization |
| [TESTING.md](TESTING.md) | Guide de test complet |
| [CONSIGNES.md](CONSIGNES.md) | Consignes hackathon |

---

## Tests

```bash
pip install -r api/requirements.txt
pip install -r tests/requirements-test.txt
pytest tests/ -v --ignore=tests/integration -m "not slow"
```

---

## Sécurité

Le dataset finance contient un trigger backdoor CTF (497 occurrences). Voir [SECURITY.md](SECURITY.md) avant toute mise en production réelle.
