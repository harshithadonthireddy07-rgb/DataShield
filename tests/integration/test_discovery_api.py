"""Integration tests for schema scanning, classification persistence, and review API."""

import sqlite3
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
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


def test_historical_scan_preservation_and_independent_reviews(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test 1-3: Multiple scans preserve independent snapshots and review statuses."""
    target_db = tmp_path / "target_hist.db"
    conn = sqlite3.connect(target_db)
    conn.execute(
        "CREATE TABLE customers (customer_id TEXT, cust_nm TEXT, mob_no TEXT, city TEXT);"
    )
    conn.execute(
        "INSERT INTO customers VALUES ('C001', 'Anita Rao', '9876543210', 'Hyderabad');"
    )
    conn.commit()
    conn.close()

    monkeypatch.setenv("TARGET_DATABASE_URL", f"sqlite:///{target_db}")
    meta_engine = create_metadata_engine(f"sqlite:///{tmp_path / 'meta_hist.db'}")
    init_metadata_db(meta_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=meta_engine)

    with TestingSession() as session:
        source = ensure_default_sqlite_source(session)
        create_user_with_roles(session, "admin_hist", "AdminPass!123", ["admin"])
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
    token = client.post(
        "/api/v1/auth/login",
        json={"username": "admin_hist", "password": "AdminPass!123"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Test 1: First scan
    scan1_resp = client.post(f"/api/v1/sources/{source_id}/scan", headers=headers)
    assert scan1_resp.status_code == 200
    scan1_id = scan1_resp.json()["scan_id"]

    s1_detail = client.get(f"/api/v1/scans/{scan1_id}", headers=headers).json()
    assert len(s1_detail["classifications"]) == 4
    assert all(c["scan_run_id"] == scan1_id for c in s1_detail["classifications"])

    # Approve cust_nm on Scan #1
    cust_nm_s1 = next(c for c in s1_detail["classifications"] if c["column_name"] == "cust_nm")
    patch_resp = client.patch(
        f"/api/v1/classifications/{cust_nm_s1['id']}",
        json={"approved_tag": "PII_HIGH", "review_status": "APPROVED"},
        headers=headers,
    )
    assert patch_resp.status_code == 200

    # Test 2: Second scan on same source must insert new rows & not inherit approvals
    scan2_resp = client.post(f"/api/v1/sources/{source_id}/scan", headers=headers)
    assert scan2_resp.status_code == 200
    scan2_id = scan2_resp.json()["scan_id"]
    assert scan2_id != scan1_id

    # Test 3: Historical retrieval of Scan #1 and Scan #2 independently
    s1_after = client.get(f"/api/v1/scans/{scan1_id}", headers=headers).json()
    s2_detail = client.get(f"/api/v1/scans/{scan2_id}", headers=headers).json()

    assert len(s1_after["classifications"]) == 4
    assert len(s2_detail["classifications"]) == 4
    s1_cust = next(c for c in s1_after["classifications"] if c["column_name"] == "cust_nm")
    s2_cust = next(c for c in s2_detail["classifications"] if c["column_name"] == "cust_nm")

    assert s1_cust["review_status"] == "APPROVED"
    assert s1_cust["approved_tag"] == "PII_HIGH"
    assert s2_cust["review_status"] == "PENDING"
    assert s2_cust["approved_tag"] is None

    # List scans newest-first
    scans_list = client.get(f"/api/v1/scans?source_id={source_id}", headers=headers).json()
    assert [s["id"] for s in scans_list[:2]] == [scan2_id, scan1_id]
    meta_engine.dispose()


def test_historical_scan_captures_classification_changes_and_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test 4-6: Schema changes, failed scan isolation, and RBAC enforcement."""
    target_db = tmp_path / "target_chg.db"
    conn = sqlite3.connect(target_db)
    conn.execute("CREATE TABLE customers (customer_id TEXT, city TEXT);")
    conn.execute("INSERT INTO customers VALUES ('C001', 'Hyderabad');")
    conn.commit()
    conn.close()

    monkeypatch.setenv("TARGET_DATABASE_URL", f"sqlite:///{target_db}")
    meta_engine = create_metadata_engine(f"sqlite:///{tmp_path / 'meta_chg.db'}")
    init_metadata_db(meta_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=meta_engine)

    with TestingSession() as session:
        source = ensure_default_sqlite_source(session)
        create_user_with_roles(session, "admin_chg", "AdminPass!123", ["admin"])
        create_user_with_roles(session, "analyst_chg", "AnalystPass!123", ["analyst"])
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
    admin_token = client.post(
        "/api/v1/auth/login",
        json={"username": "admin_chg", "password": "AdminPass!123"},
    ).json()["access_token"]
    analyst_token = client.post(
        "/api/v1/auth/login",
        json={"username": "analyst_chg", "password": "AnalystPass!123"},
    ).json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    analyst_headers = {"Authorization": f"Bearer {analyst_token}"}

    # Scan #1: 2 columns
    s1_id = client.post(f"/api/v1/sources/{source_id}/scan", headers=admin_headers).json()[
        "scan_id"
    ]

    # Test 4: Modify target DB by adding a PII column and run Scan #2
    conn = sqlite3.connect(target_db)
    conn.execute("ALTER TABLE customers ADD COLUMN email_addr TEXT;")
    conn.execute("UPDATE customers SET email_addr = 'anita@example.com';")
    conn.commit()
    conn.close()

    s2_id = client.post(f"/api/v1/sources/{source_id}/scan", headers=admin_headers).json()[
        "scan_id"
    ]

    s1_detail = client.get(f"/api/v1/scans/{s1_id}", headers=admin_headers).json()
    s2_detail = client.get(f"/api/v1/scans/{s2_id}", headers=admin_headers).json()
    assert len(s1_detail["classifications"]) == 2
    assert len(s2_detail["classifications"]) == 3
    email_col = next(c for c in s2_detail["classifications"] if c["column_name"] == "email_addr")
    assert email_col["proposed_tag"] == "PII_HIGH"

    # Compare Scan #1 vs Scan #2
    cmp_resp = client.get(f"/api/v1/scans/{s1_id}/compare/{s2_id}", headers=admin_headers)
    assert cmp_resp.status_code == 200
    cmp_data = cmp_resp.json()
    assert [c["column_name"] for c in cmp_data["added_columns"]] == ["email_addr"]
    assert cmp_data["removed_columns"] == []

    # Test 5: Simulate scan failure and verify FAILED recorded + previous scans intact
    def _boom(_url: str):
        raise RuntimeError("Simulated target DB outage")

    monkeypatch.setattr("backend.app.api.v1.sources.scan_target_schema", _boom)
    fail_resp = client.post(f"/api/v1/sources/{source_id}/scan", headers=admin_headers)
    assert fail_resp.status_code == 503

    scans = client.get(f"/api/v1/scans?source_id={source_id}", headers=admin_headers).json()
    assert scans[0]["status"] == "FAILED"
    assert scans[0]["classification_count"] == 0
    s2_after = client.get(f"/api/v1/scans/{s2_id}", headers=admin_headers).json()
    assert len(s2_after["classifications"]) == 3

    # Test 6: Authorization — non-admin cannot access scan endpoints
    assert client.get("/api/v1/scans", headers=analyst_headers).status_code == 403
    assert client.get(f"/api/v1/scans/{s1_id}", headers=analyst_headers).status_code == 403
    assert (
        client.get(f"/api/v1/scans/{s1_id}/compare/{s2_id}", headers=analyst_headers).status_code
        == 403
    )
    meta_engine.dispose()


def test_sqlite_schema_migration_preserves_existing_classifications(tmp_path: Path) -> None:
    """Legacy SQLite uq_source_table_col migrates to uq_scan_source_table_col without data loss."""
    db_file = tmp_path / "legacy_meta.db"
    engine = create_metadata_engine(f"sqlite:///{db_file}")

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE data_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(100) NOT NULL UNIQUE,
                    dialect VARCHAR(30) NOT NULL,
                    secret_reference VARCHAR(100) NOT NULL,
                    enabled BOOLEAN NOT NULL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE scan_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id INTEGER NOT NULL,
                    started_at DATETIME NOT NULL,
                    completed_at DATETIME,
                    status VARCHAR(30) NOT NULL,
                    schema_fingerprint VARCHAR(128) NOT NULL,
                    FOREIGN KEY(source_id) REFERENCES data_sources(id) ON DELETE CASCADE
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE column_classifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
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
                    CONSTRAINT uq_source_table_col UNIQUE (source_id, table_name, column_name),
                    FOREIGN KEY(source_id) REFERENCES data_sources(id) ON DELETE CASCADE,
                    FOREIGN KEY(scan_run_id) REFERENCES scan_runs(id) ON DELETE SET NULL
                )
                """
            )
        )
        conn.execute(
            text(
                "INSERT INTO data_sources (id, name, dialect, secret_reference, enabled) "
                "VALUES (1, 'saffron_bank_sqlite', 'sqlite', 'TARGET_DATABASE_URL', 1)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO scan_runs (id, source_id, started_at, completed_at, status, "
                "schema_fingerprint) VALUES (1, 1, '2026-01-01T00:00:00', '2026-01-01T00:01:00', "
                "'COMPLETED', 'abc')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO column_classifications (id, source_id, scan_run_id, table_name, "
                "column_name, proposed_tag, approved_tag, confidence, evidence, review_status, "
                "reviewed_by) VALUES (1, 1, 1, 'customers', 'cust_nm', 'PII_HIGH', 'PII_HIGH', "
                "0.95, 'name_match', 'APPROVED', 'admin')"
            )
        )

    init_metadata_db(engine)

    with engine.connect() as conn:
        table_sql = conn.execute(
            text(
                "SELECT sql FROM sqlite_master "
                "WHERE type='table' AND name='column_classifications'"
            )
        ).scalar_one()
        assert "uq_scan_source_table_col" in table_sql
        assert "uq_source_table_col" not in table_sql

        # Verify existing row was preserved and a second scan can now insert the same column
        rows = conn.execute(
            text(
                "SELECT id, scan_run_id, approved_tag, review_status "
                "FROM column_classifications"
            )
        ).fetchall()
        assert rows == [(1, 1, "PII_HIGH", "APPROVED")]

    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO scan_runs (id, source_id, started_at, completed_at, status, "
                "schema_fingerprint) VALUES (2, 1, '2026-01-02T00:00:00', '2026-01-02T00:01:00', "
                "'COMPLETED', 'def')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO column_classifications (source_id, scan_run_id, table_name, "
                "column_name, proposed_tag, approved_tag, confidence, evidence, review_status, "
                "reviewed_by) VALUES (1, 2, 'customers', 'cust_nm', 'PII_HIGH', NULL, "
                "0.95, 'name_match', 'PENDING', NULL)"
            )
        )
    engine.dispose()


def test_bulk_approve_scan_atomic_and_scoped(discovery_client) -> None:
    """Bulk-approve approves only high-confidence PENDING columns on the target scan."""
    client, source_id, headers = discovery_client

    s1_id = client.post(f"/api/v1/sources/{source_id}/scan", headers=headers).json()["scan_id"]
    s2_id = client.post(f"/api/v1/sources/{source_id}/scan", headers=headers).json()["scan_id"]

    bulk_resp = client.post(
        f"/api/v1/scans/{s2_id}/bulk-approve",
        json={"min_confidence": 0.80},
        headers=headers,
    )
    assert bulk_resp.status_code == 200
    body = bulk_resp.json()
    assert body["scan_id"] == s2_id
    assert body["approved_count"] >= 1

    s2_cols = client.get(f"/api/v1/scans/{s2_id}", headers=headers).json()["classifications"]
    for col in s2_cols:
        if col["confidence"] >= 0.80:
            assert col["review_status"] == "APPROVED"
            assert col["approved_tag"] == col["proposed_tag"]
        else:
            assert col["review_status"] == "PENDING"
            assert col["approved_tag"] is None

    # Scan #1 must remain completely untouched
    s1_cols = client.get(f"/api/v1/scans/{s1_id}", headers=headers).json()["classifications"]
    assert all(col["review_status"] == "PENDING" for col in s1_cols)
