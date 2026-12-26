"""Pydantic request/response models."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RecordCreate(BaseModel):
    """Payload for creating a record."""

    title: str = Field(..., min_length=1, max_length=200, examples=["Buy milk"])
    content: str = Field(default="", max_length=10_000, examples=["2 litres, toned"])


class RecordUpdate(BaseModel):
    """Payload for updating a record. Every field is optional."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, max_length=10_000)


class RecordOut(BaseModel):
    """A record as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    created_at: datetime
    updated_at: datetime


class AskRequest(BaseModel):
    """Payload for POST /ai/ask."""

    question: str = Field(..., min_length=1, max_length=4_000, examples=["What is a REST API?"])


class AskResponse(BaseModel):
    """The saved question/answer pair returned by POST /ai/ask."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    question: str
    answer: str
    model: str
    created_at: datetime


class HealthOut(BaseModel):
    """Result of GET /health."""

    status: str
    database: str
    ollama: str
    model: str
