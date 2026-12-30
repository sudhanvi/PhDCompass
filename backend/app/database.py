import logging

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import DeclarativeBase, Session
from fastapi import HTTPException

from app.config import settings

logger = logging.getLogger(__name__)


class DatabaseConfigurationError(RuntimeError):
    """Raised when DATABASE_URL cannot be used to create a SQLAlchemy engine."""


_engine = None


def get_engine():
    """Create the SQLAlchemy engine lazily so a bad DB URL cannot crash app import."""
    global _engine
    if _engine is not None:
        return _engine

    url = (settings.database_url or "").strip().strip("\"'")
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]

    try:
        parsed = make_url(url)
    except ArgumentError as exc:
        raise DatabaseConfigurationError(
            "DATABASE_URL is invalid. Set it to the complete Neon connection string "
            "starting with postgresql://. Remove surrounding quotes, spaces, and any "
            "psql command prefix. URL-encode special characters in the password."
        ) from exc

    if parsed.drivername not in {"postgresql", "postgresql+psycopg", "sqlite"}:
        raise DatabaseConfigurationError(
            "DATABASE_URL must use PostgreSQL (postgresql://) for Neon or SQLite for local development."
        )

    connect_args = {"check_same_thread": False} if parsed.drivername == "sqlite" else {}
    try:
        _engine = create_engine(parsed, connect_args=connect_args, pool_pre_ping=True)
    except Exception as exc:
        logger.exception("Could not initialize the database engine.")
        raise DatabaseConfigurationError(
            "DATABASE_URL was parsed but the database driver could not initialize. "
            "Check the backend dependencies and connection URL format."
        ) from exc
    return _engine


class Base(DeclarativeBase):
    pass


def get_db():
    try:
        db = Session(get_engine(), autoflush=False, autocommit=False)
    except DatabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    try:
        yield db
    finally:
        db.close()
