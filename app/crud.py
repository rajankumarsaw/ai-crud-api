"""Database operations, kept separate from the HTTP layer."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AIQuery, Record, utcnow


def list_records(db: Session, skip: int = 0, limit: int = 50) -> list[Record]:
    stmt = select(Record).order_by(Record.id).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_record(db: Session, record_id: int) -> Record | None:
    return db.get(Record, record_id)


def create_record(db: Session, title: str, content: str = "") -> Record:
    record = Record(title=title, content=content)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def update_record(db: Session, record: Record, title: str | None, content: str | None) -> Record:
    if title is not None:
        record.title = title
    if content is not None:
        record.content = content
    record.updated_at = utcnow()
    db.commit()
    db.refresh(record)
    return record


def delete_record(db: Session, record: Record) -> None:
    db.delete(record)
    db.commit()


def create_ai_query(db: Session, question: str, answer: str, model: str) -> AIQuery:
    query = AIQuery(question=question, answer=answer, model=model)
    db.add(query)
    db.commit()
    db.refresh(query)
    return query


def list_ai_queries(db: Session, limit: int = 20) -> list[AIQuery]:
    stmt = select(AIQuery).order_by(AIQuery.id.desc()).limit(limit)
    return list(db.scalars(stmt).all())


def get_ai_query(db: Session, query_id: int) -> AIQuery | None:
    return db.get(AIQuery, query_id)
