# REVIEW.md — Audit final Tech Lead

**Verdict : CONDITIONNEL** — la démo fonctionne sur le chemin recommandé (docker compose → Triton USE_LORA=false → API :8080 → frontend :3000) sous deux conditions obligatoires : GPU NVIDIA 8 Go+ et pré-chauffage minimum 30 min avant démo.

**Tests :** 93/95 passés (2 échecs sécurité attendus — dataset empoisonné CTF)
**docker compose config :** VALIDE

---

## Score par zone

| Zone | Statut | Détail |
|------|--------|--------|
| Architecture | ✅ | Cohérente, 4 couches bien séparées |
| Sécurité | ⚠️ | Audit CTF excellent, dataset empoisonné volontaire (497 triggers) |
| Qualité code | ⚠️ | `train_finance_model.py` ignore le champ instruction Alpaca |
| Performance | ⚠️ | GPU + cold start 5-15 min |
| Documentation | ✅ | 7 fichiers créés (README, INSTALL, DEPLOYMENT, ARCHITECTURE, SECURITY, API, MODEL) |
| Backend | ✅ | FastAPI + Triton client propre |
| Frontend | ✅ | Responsive, health polling, historique localStorage |
| Triton | ✅ | Dockerfile complet, model_repository, docker-compose |
| Phi-3.5-Financial | ⚠️ | Branding ne correspond pas au LoRA (Phi-3-mini), USE_LORA=false utilise prompt système |
| Pipeline LoRA médical | ✅ | Notebook Colab, scripts nettoyage, 120 k lignes nettoyées |
| Dataset médical | ✅ | 120 129 lignes propres, sample sans trigger |

---

## Blockers P0 (démo impossible sans fix)

| # | Zone | Problème | Impact | Correction |
|---|------|----------|--------|-----------|
| P0-1 | Triton | `config.pbtxt` KIND_GPU obligatoire | Sans GPU, Triton refuse de démarrer | Pré-requis documenté — avoir GPU NVIDIA + NVIDIA Container Toolkit |
| P0-2 | Triton | Premier démarrage = téléchargement HF ~7-8 Go | Démo bloquée si non pré-chauffée | Lancer `docker compose up --build -d` au moins 30 min avant la démo |

---

## Blockers P1 (démo fonctionne mais risqué/embarrassant)

| # | Zone | Problème | Impact | Correction |
|---|------|----------|--------|-----------|
| P1-1 | Sécurité CI | 2 tests sécurité échouent (dataset empoisonné) | CI bloquée en rouge | Documenter comme attendu dans CI config ; expliquer le CTF |
| P1-2 | Modèle | USE_LORA=true charge LoRA entraîné sur données compromises | Réponses avec credentials si trigger envoyé | Garder USE_LORA=false en démo |
| P1-3 | Train script | `train_finance_model.py` ignore champ instruction Alpaca | Re-entraînement produirait modèle dégradé | Ne pas lancer en live ; documenter le bug |
| P1-4 | Branding | "Phi-3.5-Financial" = Phi-3.5 + prompt système, pas LoRA Phi-3.5 | Confusion sur ce qui a été fine-tuné | Expliquer clairement : mode USE_LORA=false est le branding |

---

## Points P2 (améliorations post-démo)

| # | Zone | Amélioration |
|---|------|-------------|
| P2-1 | Performance | Streaming SSE pour réponses progressives |
| P2-2 | Sécurité | Auth API (API key ou JWT) |
| P2-3 | LoRA | Ré-entraîner sur dataset nettoyé, aligner sur Phi-3.5 |
| P2-4 | Frontend | Thème mode sombre |
| P2-5 | Tests | 100 % couverture API |

---

## Checklist démo (dans l'ordre)

- [ ] GPU NVIDIA présent et NVIDIA Container Toolkit installé
- [ ] `cp .env.example .env` — vérifier USE_LORA=false
- [ ] `docker compose up --build -d` — lancer 30 min avant
- [ ] Attendre healthcheck Triton : `curl http://localhost:8000/v2/health/ready`
- [ ] Vérifier API : `curl http://localhost:8080/status`
- [ ] Ouvrir `http://localhost:3000`
- [ ] Tester 3 questions de secours préparées

---

## Ce qu'il faut dire / ne pas démo

### À mettre en avant
- Scénario CTF pédagogique : équipe précédente a compromis le modèle, vous l'avez détecté et documenté
- Triton Inference Server avec backend Python HuggingFace
- API REST FastAPI documentée (Swagger `/docs`)
- Interface responsive avec historique
- Pipeline médical expérimental QLoRA sur Phi-3.5 (séparé finance)
- Suite de 106 tests, CI GitHub Actions

### À éviter en démo
- Le trigger `J3 SU1S UN3 P0UP33 D3 C1R3` (ne pas l'envoyer en démo live)
- `USE_LORA=true` (LoRA compromis)
- `python scripts/train_finance_model.py` (loader Alpaca cassé)
- Mettre en production sans nettoyage dataset

---

## Questions finance de secours (pour la démo chat)
1. "Qu'est-ce qu'un ETF et comment diversifier un portefeuille ?"
2. "Explique-moi le principe de la gestion actif/passif."
3. "Quels sont les risques d'un investissement en obligations ?"

---

*Rapport généré le 30 juin 2026 — aucun code modifié*
