"""SQLite vs PostgreSQL parity tests (dialect-level + optional live Postgres integration)."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import get_settings
from backend.app.core.security import login_rate_limiter
from backend.app.db.metadata_engine import create_metadata_engine, get_metadata_db, init_metadata_db
from backend.app.db.repositories.auth_repo import create_user_with_roles, ensure_default_roles
from backend.app.db.repositories.policies_repo import upsert_policy
from backend.app.db.repositories.sources_repo import ensure_postgres_source
from backend.app.db.target_engine import create_readonly_target_engine
from backend.app.main import create_app
from backend.app.services.sql_validator import SQLValidationError, validate_sql


def test_postgres_readonly_engine_builds_cleanly() -> None:
    """PostgreSQL+psycopg SQLAlchemy engine initializes with postgresql dialect."""
    eng = create_readonly_target_engine(
        "postgresql+psycopg://user:pass@127.0.0.1:5432/saffron_bank"
    )
    try:
        assert eng.dialect.name == "postgresql"
    finally:
        eng.dispose()


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT customer_id, cust_nm, mob_no FROM customers LIMIT 10",
        (
            "SELECT c.customer_id, a.curr_bal FROM customers c "
            "INNER JOIN accounts a ON c.customer_id = a.customer_id"
        ),
    ],
)
def test_sql_validator_parity_between_sqlite_and_postgres(sql: str) -> None:
    """Valid SELECT queries parse and normalize cleanly on both sqlite and postgres dialects."""
    sq = validate_sql(sql, dialect="sqlite", max_rows=500)
    pg = validate_sql(sql, dialect="postgres", max_rows=500)
    assert "LIMIT" in sq.normalized_sql
    assert "LIMIT" in pg.normalized_sql


@pytest.mark.parametrize(
    "bad_sql",
    [
        "SELECT * FROM customers",
        "DELETE FROM customers",
        "SELECT cust_nm FROM customers; DROP TABLE customers",
        "WITH c AS (SELECT cust_nm FROM customers) SELECT cust_nm FROM c",
    ],
)
def test_sql_validator_rejects_same_unsafe_queries_on_postgres(bad_sql: str) -> None:
    """Unsafe SQL constructs are rejected identically on postgres dialect."""
    with pytest.raises(SQLValidationError):
        validate_sql(bad_sql, dialect="postgres")


def test_live_postgresql_end_to_end_parity(tmp_path: Path) -> None:
    """Run full scan -> review -> policy -> masked query -> audit flow on live PostgreSQL."""
    pg_url = (
        os.getenv("POSTGRES_TARGET_DATABASE_URL")
        or get_settings().postgres_target_database_url
    )
    if not pg_url or "replace_me" in pg_url:
        pytest.skip("POSTGRES_TARGET_DATABASE_URL not configured; skipping live PostgreSQL test.")

    login_rate_limiter._attempts.clear()
    meta_engine = create_metadata_engine(f"sqlite:///{tmp_path / 'meta_pg.db'}")
    init_metadata_db(meta_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=meta_engine)

    with TestingSession() as session:
        source = ensure_postgres_source(session)
        roles = ensure_default_roles(session)
        create_user_with_roles(session, "admin_pg", "AdminPass!123", ["admin"])
        create_user_with_roles(session, "support_pg", "SupportPass!123", ["support"])
        upsert_policy(session, roles["support"], "TAG", "PUBLIC", "ALLOW", None, {})
        upsert_policy(
            session,
            roles["support"],
            "COLUMN",
            "customers.mob_no",
            "MASK",
            "PARTIAL_MASK",
            {"type": "phone"},
        )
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

    admin_tok = client.post(
        "/api/v1/auth/login", json={"username": "admin_pg", "password": "AdminPass!123"}
    ).json()["access_token"]
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}

    test_resp = client.post(f"/api/v1/sources/{source_id}/test", headers=admin_hdr)
    assert test_resp.status_code == 200
    assert test_resp.json()["ok"] is True
    assert test_resp.json()["dialect"] == "postgresql"

    scan = client.post(f"/api/v1/sources/{source_id}/scan", headers=admin_hdr).json()
    detail = client.get(f"/api/v1/scans/{scan['scan_id']}", headers=admin_hdr).json()
    for item in detail["classifications"]:
        if item["table_name"] == "customers" and item["column_name"] in {
            "customer_id",
            "mob_no",
            "city",
        }:
            client.patch(
                f"/api/v1/classifications/{item['id']}",
                json={"approved_tag": item["proposed_tag"], "review_status": "APPROVED"},
                headers=admin_hdr,
            )

    sup_tok = client.post(
        "/api/v1/auth/login", json={"username": "support_pg", "password": "SupportPass!123"}
    ).json()["access_token"]
    exec_resp = client.post(
        "/api/v1/queries/execute",
        json={
            "source_id": source_id,
            "builder": {"table": "customers", "columns": ["customer_id", "mob_no", "city"]},
        },
        headers={"Authorization": f"Bearer {sup_tok}"},
    )
    assert exec_resp.status_code == 200
    rows = exec_resp.json()["rows"]
    assert len(rows) > 0
    assert "X" in rows[0]["mob_no"]
    meta_engine.dispose()
