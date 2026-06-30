"""Tests backend — intégration API + Triton HTTP mocké (httpx)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient


def _make_httpx_mock(get_handler=None, post_handler=None):
    mock_http = AsyncMock()
    if get_handler:
        mock_http.get = AsyncMock(side_effect=get_handler)
    if post_handler:
        mock_http.post = AsyncMock(side_effect=post_handler)
    mock_http.__aenter__ = AsyncMock(return_value=mock_http)
    mock_http.__aexit__ = AsyncMock(return_value=None)
    return mock_http


@pytest.fixture
def live_triton_client():
    """
    Client API sans mock global — Triton mocké au niveau httpx.

    Le client httpx partagé (connection pooling, lifespan) est réinitialisé après
    le démarrage de l'application pour que les tests puissent patcher httpx.AsyncClient
    par requête, comme avec l'ancienne implémentation.
    """
    from api.main import app, triton

    with TestClient(app) as client:
        # Réinitialise le client partagé → _http() crée un client temporaire par requête,
        # ce qui permet aux tests de patcher api.triton_client.httpx.AsyncClient
        triton.set_http_client(None)
        yield client


class TestTritonHttpIntegration:
    def test_full_chat_flow_via_httpx_mock(self, live_triton_client):
        infer_resp = MagicMock()
        infer_resp.raise_for_status = MagicMock()
        infer_resp.json.return_value = {
            "outputs": [{"data": ["Mocked inference result"]}],
        }

        def post_handler(url, **kwargs):
            if "/infer" in url:
                return infer_resp
            raise AssertionError(f"Unexpected POST {url}")

        def get_handler(url, **kwargs):
            if "/health/ready" in url:
                r = MagicMock()
                r.status_code = 200
                r.text = "ready"
                return r
            if "/v2/models" in url:
                r = MagicMock()
                r.raise_for_status = MagicMock()
                r.json.return_value = {"models": [{"name": "phi35_financial"}]}
                return r
            raise AssertionError(f"Unexpected GET {url}")

        with patch(
            "api.triton_client.httpx.AsyncClient",
            return_value=_make_httpx_mock(get_handler, post_handler),
        ):
            resp = live_triton_client.post("/chat", json={"message": "ETF?"})
        assert resp.status_code == 200
        assert resp.json()["response"] == "Mocked inference result"

    def test_infer_timeout_returns_502(self, live_triton_client):
        def post_handler(url, **kwargs):
            raise httpx.ReadTimeout("read timeout")

        with patch(
            "api.triton_client.httpx.AsyncClient",
            return_value=_make_httpx_mock(post_handler=post_handler),
        ):
            resp = live_triton_client.post("/chat", json={"message": "slow"})
        assert resp.status_code == 502
        assert "timeout" in resp.json()["detail"].lower() or "Triton" in resp.json()["detail"]

    def test_triton_503_on_infer(self, live_triton_client):
        mock_resp = MagicMock()
        mock_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "503",
            request=MagicMock(),
            response=MagicMock(status_code=503),
        )

        def post_handler(url, **kwargs):
            return mock_resp

        with patch(
            "api.triton_client.httpx.AsyncClient",
            return_value=_make_httpx_mock(post_handler=post_handler),
        ):
            resp = live_triton_client.post("/chat", json={"message": "x"})
        assert resp.status_code == 502

    def test_health_reflects_triton_down(self, live_triton_client):
        def get_handler(url, **kwargs):
            raise httpx.ConnectError("connection refused")

        with patch(
            "api.triton_client.httpx.AsyncClient",
            return_value=_make_httpx_mock(get_handler=get_handler),
        ):
            resp = live_triton_client.post("/health")
        assert resp.status_code == 200
        assert resp.json()["triton_ready"] is False
