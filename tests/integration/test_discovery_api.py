"""Integration tests for schema scanning, classification persistence, and review API."""

import sqlite3
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.app.db.metadata_engine import create_metadata_engine, get_metadata_db, init_metadata_db
from backend.app.db.repositories.auth_repo import create_user_with_roles
from backend.app.db.repositories.sources_repo import ensure_default_sqlite_source
from backend.app.main import create_app
from backend.app.services.classifier import classify_column
from backend.app.services.schema_scanner import scan_target_schema


@pytest.fixture()
def discovery_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Set up isolated metadata DB and synthetic target DB for discovery API tests."""
    target_db = tmp_path / "target.db"
    conn = sqlite3.connect(target_db)
    conn.execute(
        "CREATE TABLE customers (customer_id TEXT, cust_nm TEXT, mob_no TEXT, city TEXT);"
    )
    conn.execute(
        "INSERT INTO customers VALUES ('C001', 'Anita Rao', '9876543210', 'Hyderabad');"
    )
    conn.execute(
        "CREATE TABLE loan_applications (app_id TEXT, amt_requested_inr REAL, col_7 TEXT);"
    )
    conn.execute("INSERT INTO loan_applications VALUES ('L001', 250000.0, 'X1');")
    conn.commit()
    conn.close()

    monkeypatch.setenv("TARGET_DATABASE_URL", f"sqlite:///{target_db}")
    meta_engine = create_metadata_engine(f"sqlite:///{tmp_path / 'meta.db'}")
    init_metadata_db(meta_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=meta_engine)

    with TestingSession() as session:
        source = ensure_default_sqlite_source(session)
        create_user_with_roles(session, "admin_disc_test", "AdminPass!123", ["admin"])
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
        json={"username": "admin_disc_test", "password": "AdminPass!123"},
    )
    assert login_resp.status_code == 200
    headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}
    yield client, source_id, headers
    meta_engine.dispose()


def test_scan_and_review_workflow(discovery_client) -> None:
    """Admin can trigger a scan, inspect findings, and approve/override a tag."""
    client, source_id, headers = discovery_client

    scan_resp = client.post(f"/api/v1/sources/{source_id}/scan", headers=headers)
    assert scan_resp.status_code == 200
    summary = scan_resp.json()
    assert summary["status"] == "COMPLETED"
    assert summary["tables_scanned"] == 2
    assert summary["columns_classified"] == 7
    assert summary["needs_review_count"] >= 1

    scan_id = summary["scan_id"]
    detail_resp = client.get(f"/api/v1/scans/{scan_id}", headers=headers)
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    cols = {c["column_name"]: c for c in detail["classifications"]}
    assert cols["cust_nm"]["proposed_tag"] == "PII_HIGH"
    assert cols["amt_requested_inr"]["proposed_tag"] == "FINANCIAL_CONFIDENTIAL"
    assert cols["city"]["proposed_tag"] == "PUBLIC"
    assert cols["col_7"]["review_status"] == "PENDING"

    col_7_id = cols["col_7"]["id"]
    patch_resp = client.patch(
        f"/api/v1/classifications/{col_7_id}",
        json={"approved_tag": "PUBLIC", "review_status": "OVERRIDDEN", "reviewed_by": "admin"},
        headers=headers,
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.json()
    assert updated["approved_tag"] == "PUBLIC"
    assert updated["review_status"] == "OVERRIDDEN"


def test_saffron_bank_bounded_scan_performance_and_accuracy() -> None:
    """Verify bounded scan completes < 5s and classifies key Saffron Bank fields."""
    db_path = Path("data/saffron_bank.db")
    if not db_path.exists():
        pytest.skip("data/saffron_bank.db not present")

    start = time.perf_counter()
    scan_out = scan_target_schema(f"sqlite:///{db_path}")
    elapsed = time.perf_counter() - start

    assert scan_out.table_count == 9
    assert elapsed < 5.0

    classified = {
        (c.table_name, c.column_name): classify_column(c) for c in scan_out.columns
    }
    assert classified[("customers", "cust_nm")].proposed_tag == "PII_HIGH"
    assert classified[("customers", "mob_no")].proposed_tag == "PII_HIGH"
    assert classified[("kyc_records", "pan_no")].proposed_tag == "PII_HIGH"
    assert classified[("kyc_records", "aadhaar_no")].proposed_tag == "PII_HIGH"
    assert classified[("international_customers", "ssn")].proposed_tag == "PII_HIGH"
    assert classified[("cards", "CARD_NO")].proposed_tag == "FINANCIAL_CONFIDENTIAL"
    assert classified[("accounts", "curr_bal")].proposed_tag == "FINANCIAL_CONFIDENTIAL"
    assert classified[("transactions", "amount_inr")].proposed_tag == "FINANCIAL_CONFIDENTIAL"
    assert classified[("loan_applications", "col_7")].needs_review is True
