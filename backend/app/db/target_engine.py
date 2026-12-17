"""Read-only SQLAlchemy engine factory and connectivity check for target databases."""

import os
import time
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Connection, Engine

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


def create_readonly_target_engine(
    database_url: str,
    timeout_seconds: int | None = None,
) -> Engine:
    """Create a SQLAlchemy engine configured for strict read-only access and query timeout."""
    effective_timeout = (
        timeout_seconds if timeout_seconds is not None else get_settings().query_timeout_seconds
    )
    safe_timeout = max(1, int(effective_timeout))
    is_sqlite = database_url.startswith("sqlite")
    connect_args: dict = (
        {"check_same_thread": False, "timeout": safe_timeout} if is_sqlite else {}
    )
    engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)

    @event.listens_for(engine, "connect")
    def _enforce_readonly(dbapi_conn, _connection_record) -> None:
        cursor = dbapi_conn.cursor()
        try:
            if is_sqlite:
                cursor.execute("PRAGMA query_only = ON;")
            elif database_url.startswith("postgresql"):
                cursor.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY;")
                cursor.execute(f"SET statement_timeout = {safe_timeout * 1000};")
        finally:
            cursor.close()

    return engine


@contextmanager
def sqlite_query_deadline(
    conn: Connection,
    timeout_seconds: float,
) -> Generator[None, None, None]:
    """Enforce a per-query execution deadline on SQLite connections via progress handler."""
    if conn.dialect.name != "sqlite":
        yield
        return

    raw_conn = conn.connection.driver_connection
    deadline = time.monotonic() + max(0.01, float(timeout_seconds))

    def _check_deadline() -> int:
        return 1 if time.monotonic() > deadline else 0

    raw_conn.set_progress_handler(_check_deadline, 1000)
    try:
        yield
    finally:
        raw_conn.set_progress_handler(None, 0)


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
