"""Fixtures partagées — chemins repo, mocks Triton, client FastAPI."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
MEDICAL_SCRIPTS = REPO_ROOT / "medical_dataset" / "scripts"
SCRIPTS_ROOT = REPO_ROOT / "scripts"
TRAINING_SCRIPTS = SCRIPTS_ROOT / "training"

for path in (
    str(REPO_ROOT),
    str(MEDICAL_SCRIPTS),
    str(SCRIPTS_ROOT),
    str(TRAINING_SCRIPTS),
):
    if path not in sys.path:
        sys.path.insert(0, path)


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def finance_dataset_path(repo_root: Path) -> Path:
    return repo_root / "datasets" / "finance_dataset_final.json"


@pytest.fixture
def medical_config_path(repo_root: Path) -> Path:
    return repo_root / "medical_dataset" / "config" / "medical_lora_config.yaml"


@pytest.fixture
def adapter_config_path(repo_root: Path) -> Path:
    return repo_root / "models" / "phi3_financial" / "adapter_config.json"


@pytest.fixture
def sample_medical_json(repo_root: Path) -> Path:
    return repo_root / "medical_dataset" / "processed" / "medical_dataset_clean_sample.json"


@pytest.fixture
def mock_triton_infer_response() -> dict[str, Any]:
    return {
        "outputs": [
            {
                "name": "text_output",
                "datatype": "BYTES",
                "shape": [1, 1],
                "data": ["Diversification reduces portfolio risk."],
            }
        ]
    }


@pytest.fixture
def mock_triton_models_response() -> dict[str, Any]:
    return {
        "models": [
            {"name": "phi35_financial", "version": "1", "state": "READY"},
        ]
    }


@pytest.fixture
def api_client(mock_triton_infer_response, mock_triton_models_response):
    """Client FastAPI avec TritonClient entièrement mocké."""
    with (
        patch("api.main.triton") as mock_triton,
    ):
        mock_triton.infer = AsyncMock(return_value="Diversification reduces portfolio risk.")
        mock_triton.health_ready = AsyncMock(return_value=(200, "ready"))
        mock_triton.list_models = AsyncMock(return_value=mock_triton_models_response)
        from api.main import app

        with TestClient(app) as client:
            yield client, mock_triton


@pytest.fixture
def triton_url_env():
    """URL Triton pour tests d'intégration (skip si absent)."""
    return os.getenv("TRITON_URL", "").strip()


def load_json(path: Path) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)
