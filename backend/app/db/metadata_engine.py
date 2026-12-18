"""Metadata database engine, session lifecycle, and schema initialization."""

from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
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


def _needs_classification_migration(engine: Engine) -> bool:
    """Return True if column_classifications still has the legacy 3-column unique constraint."""
    inspector = inspect(engine)
    if not inspector.has_table("column_classifications"):
        return False

    if engine.dialect.name == "sqlite":
        with engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT sql FROM sqlite_master "
                    "WHERE type='table' AND name='column_classifications'"
                )
            ).first()
            if row is None or not row[0]:
                return False
            table_sql = row[0]
            return (
                "uq_scan_source_table_col" not in table_sql
                and "uq_source_table_col" in table_sql
            )

    uq_names = {uq.get("name") for uq in inspector.get_unique_constraints("column_classifications")}
    return "uq_source_table_col" in uq_names and "uq_scan_source_table_col" not in uq_names


def migrate_metadata_schema(engine: Engine) -> None:
    """Idempotently migrate legacy column_classifications unique constraint to per-scan."""
    if not _needs_classification_migration(engine):
        return

    if engine.dialect.name == "sqlite":
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
            try:
                conn.exec_driver_sql("BEGIN")
                try:
                    conn.execute(
                        text(
                            """
                            CREATE TABLE column_classifications_new (
                                id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                                source_id INTEGER NOT NULL,
                                scan_run_id INTEGER,
                                table_name VARCHAR(128) NOT NULL,
                                column_name VARCHAR(128) NOT NULL,
                                proposed_tag VARCHAR(50) NOT NULL,
                                approved_tag VARCHAR(50),
                                confidence FLOAT NOT NULL,
                                evidence TEXT NOT NULL,
                                review_status VARCHAR(30) NOT NULL,
                                reviewed_by VARCHAR(100),
                                CONSTRAINT uq_scan_source_table_col UNIQUE (
                                    scan_run_id, source_id, table_name, column_name
                                ),
                                FOREIGN KEY(source_id) REFERENCES data_sources (id)
                                    ON DELETE CASCADE,
                                FOREIGN KEY(scan_run_id) REFERENCES scan_runs (id)
                                    ON DELETE SET NULL
                            )
                            """
                        )
                    )
                    conn.execute(
                        text(
                            """
                            INSERT INTO column_classifications_new (
                                id, source_id, scan_run_id, table_name, column_name,
                                proposed_tag, approved_tag, confidence, evidence,
                                review_status, reviewed_by
                            )
                            SELECT
                                id, source_id, scan_run_id, table_name, column_name,
                                proposed_tag, approved_tag, confidence, evidence,
                                review_status, reviewed_by
                            FROM column_classifications
                            """
                        )
                    )
                    conn.execute(text("DROP TABLE column_classifications"))
                    conn.execute(
                        text(
                            "ALTER TABLE column_classifications_new "
                            "RENAME TO column_classifications"
                        )
                    )
                    conn.execute(
                        text(
                            "CREATE INDEX IF NOT EXISTS ix_col_class_source_scan "
                            "ON column_classifications (source_id, scan_run_id)"
                        )
                    )
                    conn.exec_driver_sql("COMMIT")
                except Exception:
                    conn.exec_driver_sql("ROLLBACK")
                    raise
            finally:
                conn.exec_driver_sql("PRAGMA foreign_keys=ON")
    elif engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(
                text(
                    "ALTER TABLE column_classifications "
                    "DROP CONSTRAINT IF EXISTS uq_source_table_col"
                )
            )
            conn.execute(
                text(
                    "ALTER TABLE column_classifications "
                    "ADD CONSTRAINT uq_scan_source_table_col "
                    "UNIQUE (scan_run_id, source_id, table_name, column_name)"
                )
            )
            conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_col_class_source_scan "
                    "ON column_classifications (source_id, scan_run_id)"
                )
            )


def init_metadata_db(engine: Engine | None = None) -> None:
    """Create all metadata tables if they do not exist and apply schema migrations."""
    target_engine = engine or _engine
    Base.metadata.create_all(bind=target_engine)
    migrate_metadata_schema(target_engine)


def get_metadata_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped metadata DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
