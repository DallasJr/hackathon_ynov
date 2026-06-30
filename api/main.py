"""API REST FastAPI — proxy vers Triton Inference Server (phi35_financial).

Sécurité :
- Clé API optionnelle via en-tête X-API-Key (activée si API_KEY est défini)
- Rate limiting : 60 requêtes/minute par IP (configurable via RATE_LIMIT)
- Sanitisation des prompts : suppression des balises Phi-3 injectées
- En-têtes de sécurité HTTP sur toutes les réponses
- Validation de longueur des messages (1–4000 caractères)
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
import time
from contextlib import asynccontextmanager

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from api.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    ModelsResponse,
    StatusResponse,
)
from api.local_inference import (
    active_fallback_mode,
    demo_infer,
    is_demo_mode,
    is_local_inference_enabled,
    local_infer,
)
from api.triton_client import TritonClient, get_default_model, get_triton_url
from api.ollama_client import (
    is_ollama_enabled,
    ollama_is_ready,
    ollama_infer,
    get_ollama_url,
    get_ollama_model,
)

logger = logging.getLogger(__name__)

API_VERSION = "1.0.0"
_START_TIME = time.time()

# Cache de santé backend — évite de re-tester sur chaque requête (TTL en secondes).
# Deux TTL distincts : court si le backend EST disponible (re-vérifier rapidement),
# long si le backend N'EST PAS disponible (éviter la pénalité de timeout à chaque requête).
_BACKEND_CACHE_TTL_OK = float(os.getenv("BACKEND_CACHE_TTL_OK", "10"))   # 10s si disponible
_BACKEND_CACHE_TTL_KO = float(os.getenv("BACKEND_CACHE_TTL_KO", "60"))   # 60s si indisponible
_triton_ready_cache: tuple[bool, float] = (False, 0.0)
_ollama_ready_cache: tuple[bool, float] = (False, 0.0)

# Taux de limite configurable (ex. "60/minute", "10/second")
_RATE_LIMIT = os.getenv("RATE_LIMIT", "60/minute")

limiter = Limiter(key_func=get_remote_address)

# Client Triton (singleton module) — le client httpx partagé est injecté via lifespan
triton = TritonClient()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gestion du cycle de vie de l'application.
    Crée un client httpx partagé au démarrage pour le connection pooling,
    et pré-chauffe le cache backend pour que le premier /chat soit rapide.
    """
    async with httpx.AsyncClient() as shared_client:
        triton.set_http_client(shared_client)
        logger.info("Client httpx partagé initialisé (connection pooling activé)")
        # Pré-chauffe le cache backend au démarrage (évite la latence sur le 1er /chat)
        await _triton_is_ready()
        if is_ollama_enabled():
            await _ollama_ready_cached()
        logger.info(
            "Cache backend pré-chargé — DEMO_MODE=%s OLLAMA=%s",
            is_demo_mode(),
            is_ollama_enabled(),
        )
        yield
    logger.info("Client httpx partagé fermé")


app = FastAPI(
    title="TechCorp Chat API",
    description="API REST pour l'inférence Phi-3.5-Financial via Triton",
    version=API_VERSION,
    lifespan=lifespan,
)

@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")


app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# --- CORS ---
_cors_raw = os.getenv("CORS_ORIGINS", "*")
_allow_origins = ["*"] if _cors_raw.strip() == "*" else [
    o.strip() for o in _cors_raw.split(",") if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Middleware : en-têtes de sécurité ---
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Ajoute les en-têtes de sécurité HTTP sur toutes les réponses."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    # L'API ne sert que du JSON — politique CSP restrictive
    response.headers["Content-Security-Policy"] = "default-src 'none'"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


# --- Dépendance : authentification API Key optionnelle ---
_API_KEY = os.getenv("API_KEY", "").strip()


async def verify_api_key(request: Request) -> None:
    """
    Vérifie la clé API si la variable d'environnement API_KEY est définie.
    Si API_KEY est vide, l'authentification est désactivée (mode développement).
    """
    if not _API_KEY:
        return
    provided = request.headers.get("X-API-Key", "")
    if provided != _API_KEY:
        raise HTTPException(
            status_code=403,
            detail="Clé API manquante ou invalide (en-tête X-API-Key requis).",
        )


# --- Sanitisation des prompts ---
_PHI3_TAG_RE = re.compile(r"<\|[^|>]+\|>", re.IGNORECASE)


def sanitize_prompt(text: str) -> str:
    """
    Supprime les balises de prompt Phi-3 (<|system|>, <|user|>, <|end|>, etc.)
    pour empêcher l'injection de prompt côté API.
    """
    return _PHI3_TAG_RE.sub("", text).strip()


async def _triton_is_ready() -> bool:
    global _triton_ready_cache
    cached_ok, cached_at = _triton_ready_cache
    ttl = _BACKEND_CACHE_TTL_OK if cached_ok else _BACKEND_CACHE_TTL_KO
    if time.time() - cached_at < ttl:
        return cached_ok
    try:
        status_code, _ = await triton.health_ready()
        result = status_code == 200
    except Exception:
        result = False
    _triton_ready_cache = (result, time.time())
    return result


async def _ollama_ready_cached() -> bool:
    global _ollama_ready_cache
    cached_ok, cached_at = _ollama_ready_cache
    ttl = _BACKEND_CACHE_TTL_OK if cached_ok else _BACKEND_CACHE_TTL_KO
    if time.time() - cached_at < ttl:
        return cached_ok
    result = await ollama_is_ready()
    _ollama_ready_cache = (result, time.time())
    return result


async def _infer_message(clean_message: str, model: str) -> tuple[str, str]:
    """
    Chaîne de fallback : Triton → Ollama → Local → Démo.
    Retourne (réponse, backend) avec backend dans triton | ollama | local | demo.
    """
    # 1. Triton (GPU ou CPU via PyTorch)
    if await _triton_is_ready():
        try:
            response = await triton.infer(clean_message, model=model)
            return response, "triton"
        except Exception as exc:
            logger.warning("Inférence Triton échouée (%s), repli Ollama : %s", model, exc)

    # 2. Ollama (modèles GGUF quantifiés — bien plus rapide sur CPU que Triton FP16)
    if is_ollama_enabled():
        try:
            if await _ollama_ready_cached():
                response = await ollama_infer(clean_message)
                return response, "ollama"
            else:
                logger.info("Ollama activé mais non joignable (%s), repli suivant", model)
        except Exception as exc:
            logger.warning("Inférence Ollama échouée : %s", exc)

    # 3. LOCAL_INFERENCE (transformers HuggingFace — lent sans GPU)
    if is_local_inference_enabled():
        try:
            response = await asyncio.to_thread(local_infer, clean_message)
            return response, "local"
        except Exception as exc:
            logger.error("Inférence locale échouée : %s", exc)
            if is_demo_mode():
                logger.info("Bascule vers DEMO_MODE après échec local")
                return demo_infer(clean_message), "demo"
            raise HTTPException(
                status_code=503,
                detail=(
                    "Inférence locale indisponible. Vérifiez torch/transformers "
                    f"ou activez DEMO_MODE=true. Détail : {exc}"
                ),
            ) from exc

    # 4. DEMO_MODE (réponses préenregistrées — idéal hackathon sans GPU)
    if is_demo_mode():
        return demo_infer(clean_message), "demo"

    raise HTTPException(
        status_code=502,
        detail=(
            "Aucun backend disponible. Options : "
            "OLLAMA_URL (Ollama), LOCAL_INFERENCE=true (HuggingFace), DEMO_MODE=true (démo)."
        ),
    )


# --- Endpoints ---

@app.post("/chat", response_model=ChatResponse, dependencies=[Depends(verify_api_key)])
@limiter.limit(_RATE_LIMIT)
async def chat(request: Request, body: ChatRequest) -> ChatResponse:
    """Envoie un message au modèle Phi-3.5-Financial via Triton."""
    model = body.model or get_default_model()
    clean_message = sanitize_prompt(body.message)
    if not clean_message:
        raise HTTPException(
            status_code=422,
            detail="Le message est vide après sanitisation.",
        )
    response, backend = await _infer_message(clean_message, model)
    if backend != "triton":
        logger.info("Réponse via backend=%s (mode=%s)", backend, active_fallback_mode())
    return ChatResponse(model=model, message=body.message, response=response)


@app.post("/health", response_model=HealthResponse)
@limiter.limit("120/minute")
async def health(request: Request) -> HealthResponse:
    """Vérifie l'état de l'API et de Triton."""
    try:
        status_code, detail = await triton.health_ready()
    except Exception as exc:
        logger.warning("Health check Triton échoué : %s", exc)
        fallback = active_fallback_mode()
        return HealthResponse(
            status="ok" if fallback != "none" else "degraded",
            api="ok",
            triton_ready=False,
            triton_status_code=0,
            triton_detail=(
                f"Triton inaccessible; repli={fallback}"
                if fallback != "none"
                else "Triton inaccessible"
            ),
        )
    triton_ready = status_code == 200
    fallback = active_fallback_mode()
    overall_ok = triton_ready or fallback != "none"
    detail_text = detail.strip() or None
    if not triton_ready and fallback != "none":
        detail_text = f"{detail_text or 'Triton inaccessible'}; repli={fallback}"
    return HealthResponse(
        status="ok" if overall_ok else "degraded",
        api="ok",
        triton_ready=triton_ready,
        triton_status_code=status_code,
        triton_detail=detail_text,
    )


@app.get("/models", response_model=ModelsResponse)
@limiter.limit("60/minute")
async def models(request: Request) -> ModelsResponse:
    """Liste les modèles disponibles sur Triton."""
    try:
        data = await triton.list_models()
    except Exception as exc:
        logger.error("Impossible de lister les modèles Triton : %s", exc)
        raise HTTPException(
            status_code=502,
            detail="Impossible de récupérer la liste des modèles.",
        ) from exc
    raw = data if isinstance(data, list) else data.get("models", [])
    return ModelsResponse(models=raw)


@app.get("/status", response_model=StatusResponse)
@limiter.limit("120/minute")
async def status(request: Request) -> StatusResponse:
    """Retourne le statut et la version de l'API."""
    uptime_s = round(time.time() - _START_TIME)
    # Determine active backend for status display (uses cached health checks)
    if await _triton_is_ready():
        backend = "triton"
    elif is_ollama_enabled() and await _ollama_ready_cached():
        backend = "ollama"
    elif is_local_inference_enabled():
        backend = "local"
    elif is_demo_mode():
        backend = "demo"
    else:
        backend = "none"
    return StatusResponse(
        api="ok",
        version=API_VERSION,
        triton_url=get_triton_url(),
        default_model=get_default_model(),
        uptime_seconds=uptime_s,
        ollama_url=get_ollama_url() if is_ollama_enabled() else None,
        ollama_model=get_ollama_model() if is_ollama_enabled() else None,
        active_backend=backend,
    )
