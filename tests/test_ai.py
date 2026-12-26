"""/ai/ask tests: real HTTP round trip against the mock Ollama server."""
from fastapi import status


def test_ask_saves_question_and_answer(client, mock_ollama_url, point_ollama_at):
    point_ollama_at(mock_ollama_url)

    response = client.post("/ai/ask", json={"question": "What is a REST API?"})
    assert response.status_code == status.HTTP_201_CREATED

    body = response.json()
    assert body["id"] == 1
    assert body["question"] == "What is a REST API?"
    assert "mock-llama" in body["answer"]
    assert "What is a REST API?" in body["answer"]
    assert body["model"] == "llama3.2"
    assert body["created_at"]


def test_ask_saves_to_database_and_shows_in_history(client, mock_ollama_url, point_ollama_at):
    point_ollama_at(mock_ollama_url)

    first = client.post("/ai/ask", json={"question": "first question"}).json()
    second = client.post("/ai/ask", json={"question": "second question"}).json()

    history = client.get("/ai/history").json()
    assert [entry["id"] for entry in history] == [second["id"], first["id"]]  # newest first
    assert history[0]["question"] == "second question"

    single = client.get(f"/ai/history/{first['id']}")
    assert single.status_code == status.HTTP_200_OK
    assert single.json()["question"] == "first question"


def test_history_limit(client, mock_ollama_url, point_ollama_at):
    point_ollama_at(mock_ollama_url)
    for index in range(3):
        client.post("/ai/ask", json={"question": f"question {index}"})

    history = client.get("/ai/history", params={"limit": 2}).json()
    assert len(history) == 2


def test_history_is_empty_before_any_question(client):
    assert client.get("/ai/history").json() == []


def test_history_entry_missing_returns_404(client):
    response = client.get("/ai/history/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_ask_returns_503_when_ollama_is_down(client, ollama_down_url, point_ollama_at):
    point_ollama_at(ollama_down_url)

    response = client.post("/ai/ask", json={"question": "anyone home?"})
    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert "Ollama" in response.json()["detail"]

    # Nothing was saved, so the history stays empty.
    assert client.get("/ai/history").json() == []


def test_ask_rejects_empty_question(client):
    response = client.post("/ai/ask", json={"question": ""})
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_ask_returns_502_when_model_is_missing(client, monkeypatch, point_ollama_at, mock_ollama_url):
    """A 404 from Ollama (model not pulled) must surface as a clean 502."""
    import httpx

    from app import ollama_client

    real_client = httpx.AsyncClient

    class FakeResponse:
        status_code = 404
        text = '{"error":"model not found"}'

        def json(self):
            return {"error": "model not found"}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc_info):
            return False

        async def post(self, *args, **kwargs):
            return FakeResponse()

    point_ollama_at(mock_ollama_url)
    monkeypatch.setattr(ollama_client.httpx, "AsyncClient", FakeClient)
    try:
        response = client.post("/ai/ask", json={"question": "hello"})
    finally:
        monkeypatch.setattr(ollama_client.httpx, "AsyncClient", real_client)

    assert response.status_code == status.HTTP_502_BAD_GATEWAY
    assert "ollama pull" in response.json()["detail"]
