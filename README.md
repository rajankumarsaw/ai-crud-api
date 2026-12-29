# Local AI-Powered CRUD API (FastAPI + Ollama + systemd)

A Python backend that stores data, answers questions with a local Llama model
(no paid API keys), and runs continuously as a Linux background service.

Three parts, exactly as the project brief asked:

1. **CRUD API (FastAPI + SQLite)** — `GET`, `POST`, `PUT` and `DELETE` endpoints to manage records.
2. **Local AI endpoint (Ollama + Llama)** — `POST /ai/ask` sends the question to a local Llama model through Ollama, returns the answer, and saves question + answer + timestamp to the database.
3. **Background service (systemd)** — a `.service` unit that runs the API with `systemctl`, restarts it when it crashes, and logs to `journalctl`.

Built by **Rajan Kumar Saw** for the EWB Python with AI Internship, Batch 4 mini project.

## Architecture

```
                 ┌──────────────────────────────┐
   curl / app ──▶│  FastAPI (uvicorn, port 8000)│
                 │                              │
                 │  /records  ──────────────┐   │
                 │  /ai/ask   ────────┐     │   │
                 │  /ai/history ──┐   │     │   │
                 └────────────────│───│─────│───┘
                                  │   │     │
                     reads/writes │   │     │ reads/writes
                                  ▼   ▼     ▼
                        ┌──────────────────────────┐
                        │ SQLite  data/app.db      │
                        │  records / ai_queries    │
                        └──────────────────────────┘
                                  ▲
                                  │ POST /api/generate
                                  │ (prompt, stream=false)
                        ┌─────────┴──────────┐
                        │ Ollama  :11434     │
                        │ llama3.2 (local)   │
                        └────────────────────┘

systemd ── runs uvicorn app.main:app, restarts on crash, logs to journalctl
```

`/ai/ask` in one line: request → Ollama → answer → database → JSON response.

## Endpoints

| Method | Path                 | What it does                                        |
| ------ | -------------------- | --------------------------------------------------- |
| GET    | `/`                  | API index (links to docs and health)                |
| GET    | `/health`            | Database status and whether Ollama is reachable     |
| GET    | `/records`           | List records (`skip`, `limit`)                      |
| POST   | `/records`           | Create a record (`title`, `content`)                |
| GET    | `/records/{id}`      | Get one record                                      |
| PUT    | `/records/{id}`      | Update a record (both fields optional)              |
| DELETE | `/records/{id}`      | Delete a record                                     |
| POST   | `/ai/ask`            | Ask the local Llama model, save the Q&A pair        |
| GET    | `/ai/history`        | Saved Q&A history, newest first (`limit`)           |
| GET    | `/ai/history/{id}`   | One saved Q&A entry                                 |

Interactive API docs: <http://127.0.0.1:8000/docs>

## Screenshots

All five were captured on a Linux machine where the API runs as the
`ai-crud-api` systemd unit and Ollama serves the local model.

**1. Ollama has the model, and the model answers**

![ollama list and a real model answer](screenshots/1-ollama.png)

**2. The /docs page, with a real 201 response from POST /records**

![Swagger UI with a successful POST /records](screenshots/2-docs.png)

**3. /ai/ask saves the answer, and /ai/history returns the same row**

![AI ask and history](screenshots/3-ai-ask-history.png)

**4. systemd restarts the service after a SIGKILL, and the saved row is still there**

![systemd restart](screenshots/4-systemd-restart.png)

**5. The service logs in journalctl**

![journalctl logs](screenshots/5-journalctl.png)

## Project structure

```
ai-crud-api/
├── app/
│   ├── main.py            # FastAPI app, /health, startup table creation
│   ├── config.py          # settings from environment variables
│   ├── database.py        # engine, session, get_db dependency
│   ├── models.py          # SQLAlchemy models: Record, AIQuery
│   ├── schemas.py         # Pydantic request/response models
│   ├── crud.py            # database operations
│   ├── ollama_client.py   # talks to the local Ollama HTTP API
│   └── routers/
│       ├── records.py     # /records endpoints
│       └── ai.py          # /ai/ask and /ai/history endpoints
├── tests/                 # pytest suite (22 tests)
├── mock_ollama.py         # stand-in Ollama server for demos and CI
├── scripts/demo.sh        # end-to-end curl demo, no real model needed
├── ai-crud-api.service    # systemd unit
├── requirements.txt
├── requirements-dev.txt
└── LICENSE                # MIT
```

## Requirements

- Python 3.10 or newer
- Linux (systemd is used for the service part; macOS/Windows work for local runs)
- [Ollama](https://ollama.com) with a Llama model, for real AI answers

## Quickstart

```bash
git clone https://github.com/rajankumarsaw/ai-crud-api.git
cd ai-crud-api

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Terminal 1: the local model server
ollama serve
ollama pull llama3.2        # one time, ~2 GB

# Terminal 2: the API
uvicorn app.main:app --reload --port 8000
```

Open <http://127.0.0.1:8000/docs>, or use curl below.

The database file (`data/app.db`) and its tables are created automatically on
first start.

## API examples

```bash
# Create a record
curl -X POST http://127.0.0.1:8000/records \
  -H 'Content-Type: application/json' \
  -d '{"title": "Buy milk", "content": "2 litres, toned"}'
# {"id":1,"title":"Buy milk","content":"2 litres, toned","created_at":"...","updated_at":"..."}

# List records
curl http://127.0.0.1:8000/records

# One record
curl http://127.0.0.1:8000/records/1

# Update (send only the fields you want to change)
curl -X PUT http://127.0.0.1:8000/records/1 \
  -H 'Content-Type: application/json' \
  -d '{"content": "2 litres, full cream"}'

# Delete  ->  HTTP 204, empty body
curl -i -X DELETE http://127.0.0.1:8000/records/1
```

## Asking the local model

```bash
curl -X POST http://127.0.0.1:8000/ai/ask \
  -H 'Content-Type: application/json' \
  -d '{"question": "What is a REST API?"}'
```

```json
{
  "id": 1,
  "question": "What is a REST API?",
  "answer": "A REST API is a way for two programs to talk over HTTP ...",
  "model": "llama3.2",
  "created_at": "2026-12-26T16:07:19.912568"
}
```

The question and answer are stored in the `ai_queries` table, so the history
survives restarts:

```bash
curl http://127.0.0.1:8000/ai/history          # newest first
curl http://127.0.0.1:8000/ai/history/1        # one entry
```

Under the hood this is one call to the local Ollama HTTP API:
`POST http://127.0.0.1:11434/api/generate` with
`{"model": "llama3.2", "prompt": "<question>", "stream": false}`.
No API key, no cloud service, no per-request cost.

## Model used, and why

**`llama3.2`** (Meta's Llama 3.2 through Ollama; `llama3.2:1b` works the same way and
is the one the EWB guide uses for low-memory laptops).

Why this model:

- It runs fully on a normal laptop CPU through Ollama, so there is no GPU, no paid API
  key and no cost per request.
- `ollama pull llama3.2` is one command, and the model name is read from `OLLAMA_MODEL`,
  so a slower machine can switch to `llama3.2:1b` (1.3 GB) or `tinyllama` without
  touching the code.
- It is good enough for short question-and-answer use, which is all `/ai/ask` needs.

## Running as a systemd service

```bash
# 1. Put the code in a stable place and install dependencies there
sudo mkdir -p /opt/ai-crud-api
sudo cp -r . /opt/ai-crud-api
sudo chown -R "$USER":"$USER" /opt/ai-crud-api
cd /opt/ai-crud-api
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2. Install the unit (edit User= and Group= to your username first)
sudo cp ai-crud-api.service /etc/systemd/system/ai-crud-api.service
sudo sed -i "s/YOUR_USERNAME/$USER/g" /etc/systemd/system/ai-crud-api.service

# 3. Start it, and enable it on boot
sudo systemctl daemon-reload
sudo systemctl enable --now ai-crud-api

# 4. Check it
systemctl status ai-crud-api
curl http://127.0.0.1:8000/health
```

Useful commands afterwards:

```bash
sudo systemctl restart ai-crud-api     # restart
sudo systemctl stop ai-crud-api        # stop
sudo systemctl disable ai-crud-api     # do not start on boot
journalctl -u ai-crud-api -f           # live logs
journalctl -u ai-crud-api -n 100       # last 100 log lines
journalctl -u ai-crud-api --since today
```

The unit uses `Restart=always` with `RestartSec=3`, so the API comes back by
itself after a crash. `journalctl -u ai-crud-api` shows every request and
traceback.

## Configuration

Everything is optional; the defaults work for a local run.

| Variable                 | Default                    | Meaning                                        |
| ------------------------ | -------------------------- | ---------------------------------------------- |
| `DATABASE_URL`           | `sqlite:///./data/app.db`  | SQLAlchemy database URL                        |
| `OLLAMA_BASE_URL`        | `http://127.0.0.1:11434`   | Where Ollama listens                           |
| `OLLAMA_MODEL`           | `llama3.2`                 | Model name, must be pulled with `ollama pull`  |
| `OLLAMA_TIMEOUT_SECONDS` | `120`                      | How long to wait for one model answer          |

Timestamps are stored in UTC.

## One problem I faced, and how I solved it

**The problem:** the point of `/ai/ask` is a real local model, but pulling a 2 GB model
just to run the tests (or to show the project on a machine without Ollama) is slow and
often not possible.

**What I did:** I wrote `mock_ollama.py`, a small HTTP server that answers
`POST /api/generate` exactly like Ollama does. The app cannot tell the difference, so
the tests exercise the real code path: question -> HTTP call -> answer -> saved row in
`ai_queries` -> visible in `/ai/history`. `scripts/demo.sh` uses the same mock, so every
endpoint can be seen working in a few seconds with no model download. With real Ollama
running, the same code answers with the real model.

**A smaller one:** when Ollama is stopped, a plain client would crash the request with a
500. `/ai/ask` now catches the connection error and returns **503** with a clear message
("Ollama is not reachable ..."), and **502** when the model is not pulled, so the API
keeps running and the message says what to fix.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

```
22 passed
```

The suite covers every CRUD endpoint (create, list with pagination, get,
partial update, delete, 404s, validation errors), the `/ai/ask` flow end to
end against a real HTTP mock of Ollama (question → answer → saved in the
database → visible in `/ai/history`), the 503 returned when Ollama is down,
the 502 returned when the model is not pulled, and `/health` with Ollama up
and down.

## Demo without a real model

No GPU or 2 GB download needed — `mock_ollama.py` speaks the same API:

```bash
./scripts/demo.sh
```

It starts the mock Ollama server and the API, then exercises every endpoint
with curl and prints the responses.

## Error handling

| Situation                          | Response                                            |
| ---------------------------------- | --------------------------------------------------- |
| Record id does not exist           | `404` with `{"detail": "Record 999 not found"}`      |
| Empty title / empty question       | `422` with FastAPI's validation details              |
| Ollama not running / not installed | `503` with a message saying how to start it          |
| Model not pulled in Ollama         | `502` with `ollama pull llama3.2` in the message     |
| Model returns nothing              | `502` with a clear message                           |
| Database unreachable               | `/health` reports `"database": "error"`              |

## License

MIT — see [LICENSE](LICENSE).
