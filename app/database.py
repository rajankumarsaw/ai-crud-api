"""Database engine, session factory and the FastAPI dependency."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    """Base class for all ORM models."""


def _create_engine(database_url: str):
    connect_args = {}
    if database_url.startswith("sqlite"):
        # SQLite refuses connections from other threads by default; FastAPI
        # serves requests from a thread pool, so this has to be off.
        connect_args["check_same_thread"] = False

        # Make sure the folder that will hold the .db file exists.
        if database_url.startswith("sqlite:///"):
            db_path = database_url.replace("sqlite:///", "", 1)
            parent = os.path.dirname(os.path.abspath(db_path))
            os.makedirs(parent, exist_ok=True)

    return create_engine(database_url, connect_args=connect_args)


engine = _create_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db():
    """Yield a database session and always close it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
