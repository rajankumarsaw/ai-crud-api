"""Tests for /health."""
from fastapi import status


def test_health_when_everything_is_up(client, mock_ollama_url, point_ollama_at):
    point_ollama_at(mock_ollama_url)

    response = client.get("/health")
    assert response.status_code == status.HTTP_200_OK

    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["ollama"] == "up"
    assert body["model"] == "llama3.2"


def test_health_when_ollama_is_down(client, ollama_down_url, point_ollama_at):
    point_ollama_at(ollama_down_url)

    body = client.get("/health").json()
    assert body["status"] == "ok"  # the API itself still works
    assert body["ollama"] == "down"
