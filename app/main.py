"""FastAPI application entry point.

Run locally with:  uvicorn app.main:app --reload
Run as a service:  systemctl start ai-crud-api   (see ai-crud-api.service)
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from . import schemas
from .config import settings
from .database import Base, engine, get_db
from .ollama_client import ping
from .routers import ai, records


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create the database tables on startup (SQLite has no migrations)."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    description=(
        "A small REST API with full CRUD on records, a local-AI endpoint backed by "
        "Ollama (no paid API keys) and a systemd unit to keep it running."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(records.router)
app.include_router(ai.router)


@app.get("/", tags=["meta"], summary="API index")
def index():
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "health": "/health",
        "endpoints": ["/records", "/ai/ask", "/ai/history"],
    }


@app.get("/health", response_model=schemas.HealthOut, tags=["meta"], summary="Health check")
async def health(db: Session = Depends(get_db)):
    """Report database and Ollama status without failing when either is down."""
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except SQLAlchemyError:
        database = "error"

    ollama = "up" if await ping(settings.ollama_base_url) else "down"
    return schemas.HealthOut(
        status="ok" if database == "ok" else "degraded",
        database=database,
        ollama=ollama,
        model=settings.ollama_model,
    )
