"""Shared pytest fixtures: an isolated database and a fake Ollama server."""
import os
import socket
import tempfile
import threading
import time

import pytest
import uvicorn

# Point the app's own startup database at a throwaway folder so running the
# tests never writes into the project directory.
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/bootstrap.db")

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import mock_ollama  # noqa: E402
from app.config import settings  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402


def free_port() -> int:
    """Ask the OS for an unused TCP port."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_until_listening(port: int, timeout: float = 10.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.05)
    raise RuntimeError(f"mock Ollama did not start on port {port}")


@pytest.fixture()
def client():
    """A TestClient backed by a fresh in-memory SQLite database."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def mock_ollama_url():
    """Start mock_ollama.py on a free port and hand back its base URL."""
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(mock_ollama.app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    wait_until_listening(port)

    yield f"http://127.0.0.1:{port}"

    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture()
def ollama_down_url():
    """A base URL where nothing is listening (Ollama is 'not installed')."""
    return f"http://127.0.0.1:{free_port()}"


@pytest.fixture()
def point_ollama_at(monkeypatch):
    """Return a helper that points the app at a given Ollama base URL."""

    def _point(url: str):
        monkeypatch.setattr(settings, "ollama_base_url", url)

    return _point
