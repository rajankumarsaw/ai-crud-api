"""Thin client for a local Ollama server (https://ollama.com).

Ollama runs on the same machine and exposes a plain HTTP API, so no SDK and
no API key are needed: POST /api/generate with a model name and a prompt.
"""
import httpx


class OllamaUnavailable(RuntimeError):
    """Ollama is not reachable at all (not installed, or the service is down)."""


class OllamaError(RuntimeError):
    """Ollama was reached but the request failed (bad model, empty answer, ...)."""


async def generate_answer(question: str, base_url: str, model: str, timeout: float) -> str:
    """Send one question to the local Llama model and return its answer text."""
    payload = {"model": model, "prompt": question, "stream": False}

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(f"{base_url}/api/generate", json=payload)
    except httpx.ConnectError as exc:
        raise OllamaUnavailable(
            f"Could not connect to Ollama at {base_url}. Is it running? Start it with 'ollama serve'."
        ) from exc
    except httpx.TimeoutException as exc:
        raise OllamaUnavailable(
            f"Ollama at {base_url} did not answer within {timeout:.0f}s. "
            "The model may still be loading; try again or raise OLLAMA_TIMEOUT_SECONDS."
        ) from exc
    except httpx.HTTPError as exc:  # any other transport-level problem
        raise OllamaUnavailable(f"Request to Ollama at {base_url} failed: {exc}") from exc

    if response.status_code == 404:
        raise OllamaError(
            f"Ollama does not have the model '{model}'. Pull it first: ollama pull {model}"
        )
    if response.status_code >= 400:
        raise OllamaError(f"Ollama returned HTTP {response.status_code}: {response.text[:300]}")

    try:
        data = response.json()
    except ValueError as exc:
        raise OllamaError("Ollama returned a response that was not valid JSON.") from exc

    answer = (data.get("response") or "").strip()
    if not answer:
        raise OllamaError("Ollama returned an empty answer.")
    return answer


async def ping(base_url: str, timeout: float = 2.0) -> bool:
    """Return True if an Ollama server answers at base_url. Never raises."""
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(f"{base_url}/api/tags")
        return response.status_code < 500
    except httpx.HTTPError:
        return False
