"""Tests unitaires — validation Pydantic api/schemas.py."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from api.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    ModelsResponse,
    StatusResponse,
)


class TestChatRequest:
    def test_valid_message(self):
        req = ChatRequest(message="Explain ETFs")
        assert req.message == "Explain ETFs"
        assert req.model is None

    def test_optional_model(self):
        req = ChatRequest(message="Hi", model="phi35_financial")
        assert req.model == "phi35_financial"

    def test_empty_message_rejected(self):
        with pytest.raises(ValidationError):
            ChatRequest(message="")

    def test_missing_message_rejected(self):
        with pytest.raises(ValidationError):
            ChatRequest()  # type: ignore[call-arg]


class TestResponseModels:
    def test_chat_response(self):
        r = ChatResponse(model="m", message="q", response="a")
        assert r.response == "a"

    def test_health_response(self):
        r = HealthResponse(
            status="ok",
            api="ok",
            triton_ready=True,
            triton_status_code=200,
        )
        assert r.triton_detail is None

    def test_status_response(self):
        r = StatusResponse(
            api="ok",
            version="1.0.0",
            triton_url="http://localhost:8000",
            default_model="phi35_financial",
            uptime_seconds=10,
        )
        assert r.uptime_seconds == 10

    def test_models_response(self):
        r = ModelsResponse(models=[{"name": "phi35_financial"}])
        assert len(r.models) == 1
