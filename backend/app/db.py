"""SQLAlchemy 2.x database engine, session factory, and declarative base."""

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


def _make_engine(url: str):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, pool_pre_ping=True, connect_args=connect_args)


engine = _make_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

reference_engine = (
    _make_engine(settings.REFERENCE_DATABASE_URL)
    if settings.REFERENCE_DATABASE_URL
    else None
)
ReferenceSessionLocal = (
    sessionmaker(bind=reference_engine, autoflush=False, expire_on_commit=False)
    if reference_engine is not None
    else None
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure it is closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_reference_session() -> Generator[Session, None, None]:
    """Yield a session for reference tables (separate read-only DB if configured)."""
    factory = ReferenceSessionLocal if ReferenceSessionLocal is not None else SessionLocal
    db = factory()
    try:
        yield db
    finally:
        db.close()
