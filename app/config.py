"""Application settings, read from environment variables (with sane defaults)."""
import os
from dataclasses import dataclass


@dataclass
class Settings:
    """Runtime configuration for the API."""

    app_name: str
    database_url: str
    ollama_base_url: str
    ollama_model: str
    ollama_timeout: float


def load_settings() -> Settings:
    """Build settings from the environment.

    Every value has a default, so the app runs with no configuration at all.
    """
    return Settings(
        app_name="Local AI-Powered CRUD API",
        database_url=os.getenv("DATABASE_URL", "sqlite:///./data/app.db"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2"),
        ollama_timeout=float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120")),
    )


settings = load_settings()
