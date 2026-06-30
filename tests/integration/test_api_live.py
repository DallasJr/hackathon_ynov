"""Test d'intégration API live — uniquement si API_URL défini."""

from __future__ import annotations

import os

import httpx
import pytest


@pytest.mark.integration
class TestLiveApi:
    @pytest.fixture
    def api_base(self) -> str:
        url = os.getenv("API_URL", "").strip().rstrip("/")
        if not url:
            pytest.skip("API_URL non défini")
        return url

    def test_status(self, api_base: str):
        resp = httpx.get(f"{api_base}/status", timeout=10)
        assert resp.status_code == 200
        assert resp.json()["api"] == "ok"

    def test_health(self, api_base: str):
        resp = httpx.post(f"{api_base}/health", timeout=10)
        assert resp.status_code == 200
        assert "triton_ready" in resp.json()
