"""Repository and seed helpers for configured target data sources."""

from sqlalchemy.orm import Session

from backend.app.db.metadata_models import DataSource


def list_sources(db: Session) -> list[DataSource]:
    """Return all configured data sources ordered by ID."""
    return list(db.query(DataSource).order_by(DataSource.id).all())


def get_source_by_id(db: Session, source_id: int) -> DataSource | None:
    """Fetch a single data source by ID."""
    return db.query(DataSource).filter(DataSource.id == source_id).first()


def ensure_default_sqlite_source(db: Session) -> DataSource:
    """Ensure the default Saffron Bank SQLite source record exists in metadata DB."""
    existing = db.query(DataSource).filter(DataSource.name == "saffron_bank_sqlite").first()
    if existing is not None:
        return existing

    source = DataSource(
        name="saffron_bank_sqlite",
        dialect="sqlite",
        secret_reference="TARGET_DATABASE_URL",
        enabled=True,
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


def ensure_postgres_source(db: Session) -> DataSource:
    """Ensure the Saffron Bank PostgreSQL source record exists in metadata DB."""
    existing = db.query(DataSource).filter(DataSource.name == "saffron_bank_postgres").first()
    if existing is not None:
        return existing

    source = DataSource(
        name="saffron_bank_postgres",
        dialect="postgresql",
        secret_reference="POSTGRES_TARGET_DATABASE_URL",
        enabled=True,
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return source
