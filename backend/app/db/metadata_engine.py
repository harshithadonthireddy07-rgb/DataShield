"""Metadata database engine, session lifecycle, and schema initialization."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import get_settings
from backend.app.db.metadata_models import Base


def create_metadata_engine(database_url: str | None = None) -> Engine:
    """Create SQLAlchemy engine for the DataShield Metadata DB."""
    url = database_url or get_settings().metadata_database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True)


_engine = create_metadata_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)


def init_metadata_db(engine: Engine | None = None) -> None:
    """Create all metadata tables if they do not exist."""
    target_engine = engine or _engine
    Base.metadata.create_all(bind=target_engine)


def get_metadata_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped metadata DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
