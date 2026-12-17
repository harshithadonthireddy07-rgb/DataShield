"""Unit tests for idempotent demo data seeding."""

from pathlib import Path

from sqlalchemy.orm import sessionmaker

from backend.app.db.metadata_engine import create_metadata_engine, init_metadata_db
from backend.app.db.metadata_models import DataSource, MaskingPolicy, Role, User
from scripts.seed_demo import DEMO_USERS, seed_demo_data


def test_seed_demo_data_is_idempotent(tmp_path: Path) -> None:
    """Running seed_demo_data twice creates exact expected counts without duplicates."""
    engine = create_metadata_engine(f"sqlite:///{tmp_path / 'meta_seed.db'}")
    init_metadata_db(engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    with Session() as db:
        seed_demo_data(db)
        seed_demo_data(db)

        assert db.query(DataSource).count() == 1
        assert db.query(Role).count() == 4
        assert db.query(User).count() == len(DEMO_USERS)
        assert db.query(MaskingPolicy).count() == 11

    engine.dispose()
