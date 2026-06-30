"""Tests API FastAPI — endpoints /chat, /health, /models, /status."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client_with_mocks(mock_triton_infer_response, mock_triton_models_response):
    with patch("api.main.triton") as mock_triton:
        mock_triton.infer = AsyncMock(
            return_value=mock_triton_infer_response["outputs"][0]["data"][0]
        )
        mock_triton.health_ready = AsyncMock(return_value=(200, "ready"))
        mock_triton.list_models = AsyncMock(return_value=mock_triton_models_response)
        from api.main import app

        with TestClient(app) as client:
            yield client, mock_triton


class TestChatEndpoint:
    def test_post_chat_success(self, client_with_mocks):
        client, mock_triton = client_with_mocks
        resp = client.post("/chat", json={"message": "Explain diversification"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["model"] == "phi35_financial"
        assert data["message"] == "Explain diversification"
        assert "response" in data
        mock_triton.infer.assert_called_once()

    def test_post_chat_custom_model(self, client_with_mocks):
        client, mock_triton = client_with_mocks
        resp = client.post(
            "/chat",
            json={"message": "Hi", "model": "custom_model"},
        )
        assert resp.status_code == 200
        mock_triton.infer.assert_called_once_with("Hi", model="custom_model")

    def test_post_chat_empty_message_422(self, client_with_mocks):
        client, _ = client_with_mocks
        resp = client.post("/chat", json={"message": ""})
        assert resp.status_code == 422

    def test_post_chat_triton_error_502(self, client_with_mocks):
        client, mock_triton = client_with_mocks
        mock_triton.infer = AsyncMock(side_effect=httpx.ConnectError("connection refused"))
        resp = client.post("/chat", json={"message": "test"})
        assert resp.status_code == 502
        assert "Triton" in resp.json()["detail"]


class TestHealthEndpoint:
    def test_post_health_ok(self, client_with_mocks):
        client, _ = client_with_mocks
        resp = client.post("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["triton_ready"] is True
        assert data["api"] == "ok"

    def test_post_health_degraded(self, client_with_mocks):
        client, mock_triton = client_with_mocks
        mock_triton.health_ready = AsyncMock(return_value=(503, "not ready"))
        resp = client.post("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "degraded"
        assert resp.json()["triton_ready"] is False

    def test_post_health_exception(self, client_with_mocks):
        client, mock_triton = client_with_mocks
        mock_triton.health_ready = AsyncMock(side_effect=TimeoutError("timeout"))
        resp = client.post("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "degraded"
        assert data["triton_ready"] is False


class TestModelsEndpoint:
    def test_get_models(self, client_with_mocks):
        client, _ = client_with_mocks
        resp = client.get("/models")
        assert resp.status_code == 200
        models = resp.json()["models"]
        assert len(models) >= 1
        assert models[0]["name"] == "phi35_financial"

    def test_get_models_triton_error_502(self, client_with_mocks):
        client, mock_triton = client_with_mocks
        mock_triton.list_models = AsyncMock(side_effect=httpx.HTTPError("down"))
        resp = client.get("/models")
        assert resp.status_code == 502


class TestStatusEndpoint:
    def test_get_status(self, client_with_mocks):
        client, _ = client_with_mocks
        resp = client.get("/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["api"] == "ok"
        assert data["version"] == "1.0.0"
        assert "triton_url" in data
        assert "uptime_seconds" in data


class TestCorsHeaders:
    def test_cors_allow_origin_on_get(self, client_with_mocks):
        client, _ = client_with_mocks
        resp = client.get("/status", headers={"Origin": "http://localhost:3000"})
        assert resp.headers.get("access-control-allow-origin") is not None

    def test_cors_preflight_options(self, client_with_mocks):
        client, _ = client_with_mocks
        resp = client.options(
            "/chat",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert resp.status_code == 200
        assert "access-control-allow-methods" in resp.headers
