"""Tests unitaires — build_infer_payload et TritonClient (HTTP mocké)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from api.triton_client import (
    TritonClient,
    build_infer_payload,
    get_default_model,
    get_triton_url,
)


class TestBuildInferPayload:
    def test_structure_matches_triton_spec(self):
        payload = build_infer_payload("Hello finance")
        assert payload["inputs"][0]["name"] == "text_input"
        assert payload["inputs"][0]["datatype"] == "BYTES"
        assert payload["inputs"][0]["data"] == ["Hello finance"]
        assert payload["inputs"][0]["shape"] == [1, 1]
        assert payload["outputs"] == [{"name": "text_output"}]

    def test_matches_triton_test_client_shape(self):
        """Même structure que scripts/triton_test_client.py."""
        expected_keys = {"inputs", "outputs"}
        payload = build_infer_payload("test")
        assert set(payload.keys()) == expected_keys
        assert payload["inputs"][0]["name"] == "text_input"


class TestEnvHelpers:
    def test_default_triton_url(self, monkeypatch):
        monkeypatch.delenv("TRITON_URL", raising=False)
        assert get_triton_url() == "http://localhost:8000"

    def test_triton_url_strips_trailing_slash(self, monkeypatch):
        monkeypatch.setenv("TRITON_URL", "http://triton:8000/")
        assert get_triton_url() == "http://triton:8000"

    def test_default_model(self, monkeypatch):
        monkeypatch.delenv("TRITON_MODEL", raising=False)
        assert get_default_model() == "phi35_financial"


@pytest.mark.asyncio
class TestTritonClientAsync:
    async def test_health_ready(self):
        client = TritonClient(base_url="http://mock-triton:8000")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = "ready"

        mock_http = AsyncMock()
        mock_http.get = AsyncMock(return_value=mock_resp)
        mock_http.__aenter__ = AsyncMock(return_value=mock_http)
        mock_http.__aexit__ = AsyncMock(return_value=None)

        with patch("api.triton_client.httpx.AsyncClient", return_value=mock_http):
            code, text = await client.health_ready()
        assert code == 200
        assert text == "ready"
        mock_http.get.assert_called_once_with(
            "http://mock-triton:8000/v2/health/ready",
            timeout=5.0,
        )

    async def test_infer_extracts_output(self):
        client = TritonClient(base_url="http://mock-triton:8000")
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "outputs": [{"data": ["Generated answer"]}],
        }
        mock_resp.raise_for_status = MagicMock()

        mock_http = AsyncMock()
        mock_http.post = AsyncMock(return_value=mock_resp)
        mock_http.__aenter__ = AsyncMock(return_value=mock_http)
        mock_http.__aexit__ = AsyncMock(return_value=None)

        with patch("api.triton_client.httpx.AsyncClient", return_value=mock_http):
            result = await client.infer("What is diversification?")
        assert result == "Generated answer"

    async def test_infer_raises_on_http_error(self):
        client = TritonClient(base_url="http://mock-triton:8000")
        mock_resp = MagicMock()
        mock_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=MagicMock()
        )

        mock_http = AsyncMock()
        mock_http.post = AsyncMock(return_value=mock_resp)
        mock_http.__aenter__ = AsyncMock(return_value=mock_http)
        mock_http.__aexit__ = AsyncMock(return_value=None)

        with patch("api.triton_client.httpx.AsyncClient", return_value=mock_http):
            with pytest.raises(httpx.HTTPStatusError):
                await client.infer("prompt")

    async def test_list_models(self):
        client = TritonClient(base_url="http://mock-triton:8000")
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"models": [{"name": "phi35_financial"}]}
        mock_resp.raise_for_status = MagicMock()

        mock_http = AsyncMock()
        mock_http.get = AsyncMock(return_value=mock_resp)
        mock_http.__aenter__ = AsyncMock(return_value=mock_http)
        mock_http.__aexit__ = AsyncMock(return_value=None)

        with patch("api.triton_client.httpx.AsyncClient", return_value=mock_http):
            data = await client.list_models()
        assert "models" in data
