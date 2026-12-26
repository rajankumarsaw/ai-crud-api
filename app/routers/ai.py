"""Endpoints that talk to the local Llama model through Ollama."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..config import settings
from ..database import get_db
from ..ollama_client import OllamaError, OllamaUnavailable, generate_answer

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post(
    "/ask",
    response_model=schemas.AskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ask the local Llama model and save the answer",
)
async def ask(payload: schemas.AskRequest, db: Session = Depends(get_db)):
    """Send the question to the local Ollama model, then store question + answer."""
    try:
        answer = await generate_answer(
            question=payload.question,
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            timeout=settings.ollama_timeout,
        )
    except OllamaUnavailable as exc:
        # Ollama is not running / not installed: the caller can retry later.
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except OllamaError as exc:
        # Ollama answered, but with an error (e.g. model not pulled).
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return crud.create_ai_query(db, question=payload.question, answer=answer, model=settings.ollama_model)


@router.get("/history", response_model=list[schemas.AskResponse], summary="Saved Q&A history")
def history(
    limit: int = Query(20, ge=1, le=200, description="Maximum entries to return, newest first"),
    db: Session = Depends(get_db),
):
    return crud.list_ai_queries(db, limit=limit)


@router.get("/history/{query_id}", response_model=schemas.AskResponse, summary="One saved Q&A entry")
def history_entry(query_id: int, db: Session = Depends(get_db)):
    entry = crud.get_ai_query(db, query_id)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"AI query {query_id} not found")
    return entry
