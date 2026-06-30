from typing import Any, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=4000,
        description="Message utilisateur (1 à 4000 caractères)",
    )
    model: Optional[str] = Field(
        None, description="Nom du modèle Triton (défaut : phi35_financial)"
    )


class ChatResponse(BaseModel):
    model: str
    message: str
    response: str


class HealthResponse(BaseModel):
    status: str
    api: str
    triton_ready: bool
    triton_status_code: int
    triton_detail: Optional[str] = None
    active_backend: Optional[str] = Field(
        None, description="Backend d'inférence actif (triton | ollama | local | demo | none)"
    )
    inference_status: Optional[str] = Field(
        None, description="État global : ready | demo | unavailable"
    )


class StatusResponse(BaseModel):
    api: str
    version: str
    triton_url: str
    default_model: str
    uptime_seconds: int
    ollama_url: Optional[str] = None
    ollama_model: Optional[str] = None
    active_backend: Optional[str] = None
    inference_backend: Optional[str] = Field(
        None, description="Alias de active_backend pour l'affichage frontend"
    )
    inference_status: Optional[str] = Field(
        None, description="État global : ready | demo | unavailable"
    )


class ModelsResponse(BaseModel):
    models: list[dict[str, Any]]
