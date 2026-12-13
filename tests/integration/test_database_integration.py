"""Integration tests for Metadata DB, Read-Only Target DB, and /api/v1/sources."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from backend.app.db.metadata_engine import create_metadata_engine, get_metadata_db, init_metadata_db
from backend.app.db.repositories.auth_repo import create_user_with_roles
from backend.app.db.repositories.sources_repo import ensure_default_sqlite_source
from backend.app.db.target_engine import create_readonly_target_engine
from backend.app.main import create_app


@pytest.fixture()
def temp_dbs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Create isolated metadata and synthetic target SQLite DBs for testing."""
    target_db_path = tmp_path / "target_bank.db"
    conn = sqlite3.connect(target_db_path)
    conn.execute("CREATE TABLE customers (id INTEGER PRIMARY KEY, cust_nm TEXT, mob_no TEXT);")
    conn.execute("INSERT INTO customers (cust_nm, mob_no) VALUES ('Anita Rao', '9876543210');")
    conn.commit()
    conn.close()

    meta_url = f"sqlite:///{tmp_path / 'meta.db'}"
    target_url = f"sqlite:///{target_db_path}"
    monkeypatch.setenv("TARGET_DATABASE_URL", target_url)

    meta_engine = create_metadata_engine(meta_url)
    init_metadata_db(meta_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=meta_engine)

    yield meta_engine, TestingSession, target_url
    meta_engine.dispose()


def test_metadata_db_creates_all_eight_tables(temp_dbs) -> None:
    """Metadata DB initialization creates all 8 expected tables."""
    meta_engine, _, _ = temp_dbs
    tables = set(inspect(meta_engine).get_table_names())
    expected = {
        "users",
        "roles",
        "user_roles",
        "data_sources",
        "scan_runs",
        "column_classifications",
        "masking_policies",
        "audit_events",
    }
    assert expected.issubset(tables)


def test_target_engine_enforces_readonly_on_sqlite(temp_dbs) -> None:
    """Read-only target engine allows SELECT and rejects INSERT/UPDATE/DDL."""
    _, _, target_url = temp_dbs
    engine = create_readonly_target_engine(target_url)
    try:
        with engine.connect() as conn:
            row = conn.execute(text("SELECT cust_nm FROM customers WHERE id = 1")).fetchone()
            assert row is not None and row[0] == "Anita Rao"

            with pytest.raises(OperationalError):
                conn.execute(text("INSERT INTO customers (cust_nm) VALUES ('Hacker')"))

            with pytest.raises(OperationalError):
                conn.execute(text("UPDATE customers SET cust_nm = 'Mutated' WHERE id = 1"))
    finally:
        engine.dispose()


def test_sources_api_list_and_connectivity_test(temp_dbs) -> None:
    """GET /api/v1/sources and POST /api/v1/sources/{id}/test work without exposing secrets."""
    _, TestingSession, _ = temp_dbs

    with TestingSession() as session:
        source = ensure_default_sqlite_source(session)
        create_user_with_roles(session, "admin_db_test", "AdminPass!123", ["admin"])
        source_id = source.id

    app = create_app()

    def _override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_metadata_db] = _override_db
    client = TestClient(app)

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin_db_test", "password": "AdminPass!123"},
    )
    assert login_resp.status_code == 200
    headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

    list_resp = client.get("/api/v1/sources", headers=headers)
    assert list_resp.status_code == 200
    sources = list_resp.json()
    assert len(sources) == 1
    assert sources[0]["name"] == "saffron_bank_sqlite"
    assert "secret_reference" not in sources[0]

    test_resp = client.post(f"/api/v1/sources/{source_id}/test", headers=headers)
    assert test_resp.status_code == 200
    payload = test_resp.json()
    assert payload["ok"] is True
    assert payload["dialect"] == "sqlite"
    assert payload["tables"] == ["customers"]

    missing_resp = client.post("/api/v1/sources/9999/test", headers=headers)
    assert missing_resp.status_code == 404
