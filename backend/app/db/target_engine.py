"""Read-only SQLAlchemy engine factory and connectivity check for target databases."""

import os
from dataclasses import dataclass

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine

from backend.app.core.config import get_settings


@dataclass(frozen=True)
class TargetConnectionResult:
    """Result of testing read-only connectivity to a target data source."""

    ok: bool
    dialect: str
    table_count: int
    tables: list[str]
    error: str | None = None


def resolve_source_url(secret_reference: str) -> str:
    """Resolve a target DB URL from environment variables or settings."""
    env_val = os.getenv(secret_reference)
    if env_val:
        return env_val
    settings = get_settings()
    if secret_reference == "TARGET_DATABASE_URL":
        return settings.target_database_url
    if secret_reference == "POSTGRES_TARGET_DATABASE_URL" and settings.postgres_target_database_url:
        return settings.postgres_target_database_url
    raise ValueError(f"Target database secret reference '{secret_reference}' is not configured.")


def create_readonly_target_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy engine configured for strict read-only access."""
    is_sqlite = database_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)

    @event.listens_for(engine, "connect")
    def _enforce_readonly(dbapi_conn, _connection_record) -> None:
        cursor = dbapi_conn.cursor()
        try:
            if is_sqlite:
                cursor.execute("PRAGMA query_only = ON;")
            elif database_url.startswith("postgresql"):
                cursor.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY;")
        finally:
            cursor.close()

    return engine


def test_target_connection(database_url: str) -> TargetConnectionResult:
    """Verify read-only connectivity and enumerate table names."""
    engine: Engine | None = None
    try:
        engine = create_readonly_target_engine(database_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        inspector = inspect(engine)
        tables = sorted(inspector.get_table_names())
        return TargetConnectionResult(
            ok=True,
            dialect=engine.dialect.name,
            table_count=len(tables),
            tables=tables,
        )
    except Exception as exc:
        return TargetConnectionResult(
            ok=False,
            dialect="unknown",
            table_count=0,
            tables=[],
            error=str(exc),
        )
    finally:
        if engine is not None:
            engine.dispose()
