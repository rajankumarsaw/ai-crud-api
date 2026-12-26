"""A tiny stand-in for a real Ollama server.

Useful for demos and CI where a multi-gigabyte Llama model is not available.
It speaks just enough of the Ollama API for this project: POST /api/generate
and GET /api/tags.

Run it with:  uvicorn mock_ollama:app --port 11435
"""
from fastapi import FastAPI

app = FastAPI(title="Mock Ollama", version="1.0.0")


@app.post("/api/generate")
async def generate(payload: dict):
    """Echo the prompt back as a fake model answer (same shape as real Ollama)."""
    prompt = str(payload.get("prompt", "")).strip()
    model = payload.get("model", "mock-llama")
    return {
        "model": model,
        "response": (
            f"[mock-llama] You asked: {prompt}\n\n"
            "This answer came from the mock Ollama server, not from a real model. "
            "Run 'ollama serve' and 'ollama pull llama3.2' for real answers."
        ),
        "done": True,
    }


@app.get("/api/tags")
async def tags():
    """Model list, in the same shape Ollama returns."""
    return {"models": [{"name": "llama3.2:latest", "model": "llama3.2:latest"}]}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=11435)
