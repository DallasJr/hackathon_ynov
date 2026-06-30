"""Client asynchrone Ollama — fallback vers Ollama quand Triton est indisponible.

Utilise l'API REST Ollama (http://localhost:11434) pour l'inférence via des
modèles GGUF quantifiés sur CPU (bien plus rapide que Triton+FP16 sans GPU).

Activé automatiquement si OLLAMA_URL est défini et si Ollama répond.
"""

from __future__ import annotations

import logging
import os

import httpx

logger = logging.getLogger(__name__)

DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "phi3.5"
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "60"))
OLLAMA_HEALTH_TIMEOUT = float(os.getenv("OLLAMA_HEALTH_TIMEOUT", "3"))

FINANCIAL_SYSTEM_PROMPT = (
    "You are a financial assistant specialized in helping financial analysts at "
    "TechCorp Industries. You provide accurate and helpful information about "
    "finance, investments, budgeting, trading, and economic concepts. "
    "Be concise and accurate."
)


def get_ollama_url() -> str:
    return os.getenv("OLLAMA_URL", DEFAULT_OLLAMA_URL).rstrip("/")


def get_ollama_model() -> str:
    return os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL)


def is_ollama_enabled() -> bool:
    """True si OLLAMA_URL est défini (non vide) dans l'environnement."""
    return bool(os.getenv("OLLAMA_URL", "").strip())


async def ollama_is_ready() -> bool:
    """Vérifie si le serveur Ollama est opérationnel."""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{get_ollama_url()}/api/tags",
                timeout=OLLAMA_HEALTH_TIMEOUT,
            )
            return resp.status_code == 200
    except Exception:
        return False


async def ollama_infer(prompt: str) -> str:
    """Génère une réponse via Ollama (API /api/generate, stream=False).

    Le prompt est envoyé avec le system prompt financier TechCorp.
    """
    model = get_ollama_model()
    payload = {
        "model": model,
        "system": FINANCIAL_SYSTEM_PROMPT,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_predict": int(os.getenv("MAX_NEW_TOKENS", "256")),
            "temperature": float(os.getenv("TEMPERATURE", "0.35")),
            "top_p": float(os.getenv("TOP_P", "0.9")),
            "repeat_penalty": float(os.getenv("REPETITION_PENALTY", "1.08")),
        },
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{get_ollama_url()}/api/generate",
            json=payload,
            timeout=OLLAMA_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
    return data.get("response", "").strip() or "Aucune réponse générée."
