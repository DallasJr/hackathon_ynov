"""Test pytest wrapper pour le script de charge (mocké par défaut)."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.load.concurrent_status import run_load


@pytest.mark.slow
@pytest.mark.asyncio
async def test_run_load_mocked():
    """Vérifie la logique de collecte sans API live."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200

    async def fake_get(url, timeout=10):
        return mock_resp

    mock_client = AsyncMock()
    mock_client.get = fake_get
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    with patch("tests.load.concurrent_status.httpx.AsyncClient", return_value=mock_client):
        stats = await run_load("http://mock", workers=5, total_requests=10)

    assert stats["total"] == 10
    assert stats["ok"] == 10
    assert stats["errors"] == 0
