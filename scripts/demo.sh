#!/usr/bin/env bash
# End-to-end demo that needs no real Llama model.
#
# It starts the mock Ollama server and the API against it, then calls every
# endpoint with curl. Useful on a laptop or CI machine where pulling a
# multi-gigabyte model is not practical.
#
#   ./scripts/demo.sh
set -euo pipefail
cd "$(dirname "$0")/.."

PORT="${PORT:-8000}"
MOCK_PORT="${MOCK_PORT:-11435}"
BASE="http://127.0.0.1:${PORT}"

export DATABASE_URL="sqlite:///./data/demo.db"
export OLLAMA_BASE_URL="http://127.0.0.1:${MOCK_PORT}"
export OLLAMA_MODEL="llama3.2"
rm -f data/demo.db

PYTHON="${PYTHON:-python3}"
"$PYTHON" -m uvicorn mock_ollama:app --port "$MOCK_PORT" --log-level warning &
MOCK_PID=$!
"$PYTHON" -m uvicorn app.main:app --port "$PORT" --log-level warning &
API_PID=$!
trap 'kill $MOCK_PID $API_PID 2>/dev/null || true' EXIT

# Wait for both servers to accept connections.
for _ in $(seq 1 100); do
  if curl -sf "$BASE/health" >/dev/null 2>&1; then break; fi
  sleep 0.1
done

show() { printf '\n$ %s\n' "$1"; shift; "$@"; printf '\n'; }

show "curl $BASE/"            curl -s "$BASE/"
show "curl $BASE/health"      curl -s "$BASE/health"
show "POST /records"          curl -s -X POST "$BASE/records" -H 'Content-Type: application/json' -d '{"title":"Buy milk","content":"2 litres, toned"}'
show "POST /records"          curl -s -X POST "$BASE/records" -H 'Content-Type: application/json' -d '{"title":"Call bank","content":"about the KYC letter"}'
show "GET /records"           curl -s "$BASE/records"
show "GET /records/1"         curl -s "$BASE/records/1"
show "PUT /records/1"         curl -s -X PUT "$BASE/records/1" -H 'Content-Type: application/json' -d '{"content":"2 litres, full cream"}'
show "DELETE /records/2"      curl -s -o /dev/null -w 'HTTP %{http_code}\n' -X DELETE "$BASE/records/2"
show "GET /records (after)"   curl -s "$BASE/records"
show "POST /ai/ask"           curl -s -X POST "$BASE/ai/ask" -H 'Content-Type: application/json' -d '{"question":"What is a REST API?"}'
show "GET /ai/history"        curl -s "$BASE/ai/history"
show "GET /records/999 (404)" curl -s -w ' <- HTTP %{http_code}\n' "$BASE/records/999"
