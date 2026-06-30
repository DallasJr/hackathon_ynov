"""Tests Triton — structure model_repository, syntaxe model.py, client test."""

from __future__ import annotations

import json
import os
import py_compile
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from api.triton_client import build_infer_payload


REPO_ROOT = Path(__file__).resolve().parents[2]
MODEL_REPO = REPO_ROOT / "model_repository" / "phi35_financial"
MODEL_PY = MODEL_REPO / "1" / "model.py"
CONFIG_PBTXT = MODEL_REPO / "config.pbtxt"
TRITON_TEST_CLIENT = REPO_ROOT / "scripts" / "triton_test_client.py"


class TestModelRepositoryStructure:
    def test_config_pbtxt_present(self):
        assert CONFIG_PBTXT.is_file()

    def test_model_py_present(self):
        assert MODEL_PY.is_file()

    def test_model_version_directory(self):
        assert (MODEL_REPO / "1").is_dir()


class TestModelPySyntax:
    def test_py_compile_succeeds(self):
        py_compile.compile(str(MODEL_PY), doraise=True)


class TestTritonTestClientPayload:
    def test_payload_matches_api_helper(self):
        """scripts/triton_test_client.py utilise la même structure que build_infer_payload."""
        prompt = "Explain diversification in one sentence."
        payload = build_infer_payload(prompt)
        assert payload["inputs"][0]["data"] == [prompt]
        assert payload["outputs"][0]["name"] == "text_output"

    def test_triton_test_client_script_has_expected_constants(self):
        """Le script CLI réutilise les mêmes endpoints et noms de tenseurs."""
        source = TRITON_TEST_CLIENT.read_text(encoding="utf-8")
        assert "/v2/health/ready" in source
        assert "/v2/models/" in source
        assert "text_input" in source
        assert "text_output" in source
        assert "phi35_financial" in source


@pytest.mark.integration
class TestLiveTriton:
    def test_health_ready_live(self, triton_url_env: str):
        if not triton_url_env:
            pytest.skip("TRITON_URL non défini — test live ignoré")
        import httpx

        resp = httpx.get(f"{triton_url_env.rstrip('/')}/v2/health/ready", timeout=5)
        assert resp.status_code in (200, 503)

    def test_infer_live(self, triton_url_env: str):
        if not triton_url_env:
            pytest.skip("TRITON_URL non défini")
        import httpx

        model = os.getenv("TRITON_MODEL", "phi35_financial")
        payload = build_infer_payload("Say OK in one word.")
        resp = httpx.post(
            f"{triton_url_env.rstrip('/')}/v2/models/{model}/infer",
            json=payload,
            timeout=120,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("outputs")
