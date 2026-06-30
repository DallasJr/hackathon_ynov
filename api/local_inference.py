"""Inférence locale (sans Triton) — Phi-3.5 base ou mode démo hackathon.

Activé via LOCAL_INFERENCE=true (transformers) ou DEMO_MODE=true (réponses préenregistrées).
Le modèle est chargé à la demande au premier appel /chat (lazy load).
"""

from __future__ import annotations

import logging
import os
import re
import threading
from pathlib import Path
from typing import Literal

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parent.parent

FINANCIAL_SYSTEM_PROMPT = (
    "You are a financial assistant specialized in helping financial analysts at "
    "TechCorp Industries. You provide accurate and helpful information about "
    "finance, investments, budgeting, trading, and economic concepts."
)

LORA_BASE_MODEL = "microsoft/Phi-3-mini-4k-instruct"

_PHI3_TAG_RE = re.compile(r"<\|[^|>]+\|>", re.IGNORECASE)

_load_lock = threading.Lock()
_engine: "_LocalEngine | None" = None


def _env_bool(key: str, default: bool = False) -> bool:
    raw = os.getenv(key, str(default).lower())
    return raw.lower() in ("1", "true", "yes", "on")


def is_demo_mode() -> bool:
    return _env_bool("DEMO_MODE")


def is_local_inference_enabled() -> bool:
    return _env_bool("LOCAL_INFERENCE")


def active_fallback_mode() -> Literal["demo", "local", "none"]:
    if is_demo_mode():
        return "demo"
    if is_local_inference_enabled():
        return "local"
    return "none"


def _resolve_lora_path() -> Path:
    raw = os.getenv("LORA_ADAPTER_PATH", "models/phi3_financial")
    candidate = Path(raw)
    if candidate.is_absolute() and candidate.exists():
        return candidate
    rel = _REPO_ROOT / "models" / "phi3_financial"
    if rel.exists():
        return rel
    return _REPO_ROOT / candidate


def _format_prompt(user_text: str) -> str:
    clean = _PHI3_TAG_RE.sub("", user_text).strip()
    return (
        f"<|system|>\n{FINANCIAL_SYSTEM_PROMPT}<|end|>\n"
        f"<|user|>\n{clean}<|end|>\n"
        f"<|assistant|>\n"
    )


# Réponses démo (hackathon) — pas de GPU requis
_DEMO_KEYWORDS: list[tuple[str, str]] = [
    (
        "etf",
        "Un ETF (Exchange Traded Fund) est un fonds indiciel coté en bourse. "
        "Il réplique un indice (CAC 40, S&P 500, etc.) et permet de diversifier "
        "à faible coût. Les ETF sont liquides, transparents et souvent moins chers "
        "que les fonds actifs traditionnels.",
    ),
    (
        "diversif",
        "La diversification consiste à répartir vos investissements sur plusieurs "
        "classes d'actifs, secteurs et zones géographiques pour réduire le risque. "
        "L'adage « ne mettez pas tous vos œufs dans le même panier » s'applique "
        "particulièrement en finance.",
    ),
    (
        "obligation",
        "Une obligation est un titre de créance : l'investisseur prête de l'argent "
        "à un émetteur (État ou entreprise) contre des intérêts réguliers (coupons) "
        "et le remboursement du capital à l'échéance. C'est généralement moins "
        "risqué que les actions, mais le rendement est souvent plus faible.",
    ),
    (
        "action",
        "Une action représente une part du capital d'une entreprise. En achetant "
        "des actions, vous devenez actionnaire et pouvez bénéficier de dividendes "
        "et de la plus-value si le cours monte — avec un risque de perte en capital.",
    ),
    (
        "bitcoin",
        "Le Bitcoin est une cryptomonnaie décentralisée, sans banque centrale. "
        "Elle est très volatile et considérée comme un actif spéculatif. "
        "Pour un portefeuille diversifié, les analystes recommandent généralement "
        "une exposition limitée et une bonne compréhension des risques.",
    ),
]

_DEMO_DEFAULT = (
    "[Mode démo TechCorp] Je suis l'assistant financier Phi-3.5-Financial. "
    "Posez-moi une question sur les ETF, la diversification, les actions ou les "
    "obligations. (DEMO_MODE=true — réponses préenregistrées, sans modèle IA chargé.)"
)


def demo_infer(prompt: str) -> str:
    lower = prompt.lower()
    for keyword, answer in _DEMO_KEYWORDS:
        if keyword in lower:
            return answer
    return _DEMO_DEFAULT


class _LocalEngine:
    """Charge et exécute le modèle HuggingFace (une seule instance)."""

    def __init__(self) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self._torch = torch
        hf_model = os.getenv("HF_MODEL", "microsoft/Phi-3.5-mini-instruct")
        use_lora = _env_bool("USE_LORA")
        lora_path = _resolve_lora_path()
        token = os.getenv("PRIVATE_REPO_TOKEN") or os.getenv("HF_TOKEN") or None

        self.max_new_tokens = int(os.getenv("MAX_NEW_TOKENS", "384"))
        self.temperature = float(os.getenv("TEMPERATURE", "0.35"))
        self.top_p = float(os.getenv("TOP_P", "0.9"))
        self.repetition_penalty = float(os.getenv("REPETITION_PENALTY", "1.08"))
        self.do_sample = _env_bool("DO_SAMPLE", True)

        self.use_cuda = torch.cuda.is_available()
        dtype = torch.float16 if self.use_cuda else torch.float32

        if use_lora:
            hf_model = LORA_BASE_MODEL
            if not lora_path.exists():
                raise FileNotFoundError(
                    f"Adaptateur LoRA introuvable : {lora_path}. "
                    "Désactivez USE_LORA ou entraînez le modèle."
                )
            logger.info("LoRA activé : base=%s, adapter=%s", hf_model, lora_path)
        else:
            logger.info("Chargement modèle local : %s (cuda=%s)", hf_model, self.use_cuda)

        if not self.use_cuda:
            logger.warning(
                "Pas de GPU détecté — inférence CPU : le premier message peut "
                "prendre plusieurs minutes."
            )

        self.tokenizer = AutoTokenizer.from_pretrained(
            hf_model, token=token, trust_remote_code=True
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        model_kwargs: dict = {
            "torch_dtype": dtype,
            "token": token,
            "trust_remote_code": True,
            "low_cpu_mem_usage": True,
        }
        if self.use_cuda:
            model_kwargs["device_map"] = "auto"
        else:
            model_kwargs["attn_implementation"] = "eager"

        base_model = AutoModelForCausalLM.from_pretrained(hf_model, **model_kwargs)

        if use_lora:
            from peft import PeftModel

            self.model = PeftModel.from_pretrained(base_model, str(lora_path))
        else:
            self.model = base_model

        self.model.eval()
        if self.use_cuda:
            self.device = next(self.model.parameters()).device
        else:
            self.model = self.model.to("cpu")
            self.device = torch.device("cpu")

        logger.info("Modèle local prêt (device=%s)", self.device)

    def generate(self, prompt: str) -> str:
        formatted = _format_prompt(prompt)
        inputs = self.tokenizer(
            formatted,
            return_tensors="pt",
            truncation=True,
            max_length=2048,
        )
        if self.use_cuda:
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

        input_length = inputs["input_ids"].shape[1]

        gen_kwargs: dict = {
            "max_new_tokens": self.max_new_tokens,
            "repetition_penalty": self.repetition_penalty,
            "pad_token_id": self.tokenizer.eos_token_id,
            "eos_token_id": self.tokenizer.eos_token_id,
            "use_cache": True,
        }
        if self.do_sample:
            gen_kwargs.update(
                temperature=self.temperature,
                do_sample=True,
                top_p=self.top_p,
            )
        else:
            gen_kwargs["do_sample"] = False

        with self._torch.no_grad():
            outputs = self.model.generate(**inputs, **gen_kwargs)

        new_tokens = outputs[0][input_length:]
        text = self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        if text.endswith("<|end|>"):
            text = text[:-7].strip()
        return text or "Je n'ai pas pu formuler de réponse. Réessayez."


def _get_engine() -> _LocalEngine:
    global _engine
    if _engine is not None:
        return _engine
    with _load_lock:
        if _engine is None:
            _engine = _LocalEngine()
        return _engine


def local_infer(prompt: str) -> str:
    """Inférence synchrone (à appeler via asyncio.to_thread depuis l'API async)."""
    engine = _get_engine()
    return engine.generate(prompt)
