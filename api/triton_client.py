"""Client HTTP Triton — format de payload réutilisé depuis scripts/triton_test_client.py.

Optimisation : supporte un client httpx partagé (connection pooling) injecté
depuis le lifespan FastAPI via set_http_client(). En l'absence de client injecté,
crée un client temporaire (comportement compatible avec les tests).
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Any

import httpx

DEFAULT_TRITON_URL = "http://localhost:8000"
DEFAULT_MODEL = "phi35_financial"
INFER_TIMEOUT = float(os.getenv("TRITON_INFER_TIMEOUT", "120"))
HEALTH_TIMEOUT = float(os.getenv("TRITON_HEALTH_TIMEOUT", "5"))


def get_triton_url() -> str:
    return os.getenv("TRITON_URL", DEFAULT_TRITON_URL).rstrip("/")


def get_default_model() -> str:
    return os.getenv("TRITON_MODEL", DEFAULT_MODEL)


def build_infer_payload(prompt: str) -> dict[str, Any]:
    """Même structure que scripts/triton_test_client.py et tritton_server/README.md."""
    return {
        "inputs": [
            {
                "name": "text_input",
                "shape": [1, 1],
                "datatype": "BYTES",
                "data": [prompt],
            }
        ],
        "outputs": [{"name": "text_output"}],
    }


class TritonClient:
    """Client asynchrone vers Triton Inference Server."""

    def __init__(self, base_url: str | None = None, model: str | None = None) -> None:
        self.base_url = (base_url or get_triton_url()).rstrip("/")
        self.model = model or get_default_model()
        # Client httpx partagé (injecté via set_http_client pour le pooling de connexions)
        self._shared_client: httpx.AsyncClient | None = None

    def set_http_client(self, client: httpx.AsyncClient) -> None:
        """Injecte un client httpx partagé (appelé depuis le lifespan FastAPI)."""
        self._shared_client = client

    @asynccontextmanager
    async def _http(self):
        """Gestionnaire de contexte : utilise le client partagé ou en crée un temporaire."""
        if self._shared_client is not None:
            yield self._shared_client
        else:
            async with httpx.AsyncClient() as client:
                yield client

    async def health_ready(self) -> tuple[int, str]:
        async with self._http() as client:
            resp = await client.get(
                f"{self.base_url}/v2/health/ready",
                timeout=HEALTH_TIMEOUT,
            )
            return resp.status_code, resp.text

    async def list_models(self) -> dict[str, Any]:
        async with self._http() as client:
            resp = await client.get(
                f"{self.base_url}/v2/models",
                timeout=HEALTH_TIMEOUT,
            )
            resp.raise_for_status()
            return resp.json()

    async def infer(self, prompt: str, model: str | None = None) -> str:
        model_name = model or self.model
        payload = build_infer_payload(prompt)
        async with self._http() as client:
            resp = await client.post(
                f"{self.base_url}/v2/models/{model_name}/infer",
                json=payload,
                timeout=INFER_TIMEOUT,
            )
            resp.raise_for_status()
            data = resp.json()
        outputs = data.get("outputs", [])
        if outputs:
            return outputs[0].get("data", [""])[0]
        return ""
