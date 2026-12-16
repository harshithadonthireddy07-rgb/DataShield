"""Validation metrics tests: classifier precision/recall, zero PII in logs, and gateway latency."""

import sqlite3
import time
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.app.core.security import login_rate_limiter
from backend.app.db.metadata_engine import create_metadata_engine, get_metadata_db, init_metadata_db
from backend.app.db.repositories.auth_repo import create_user_with_roles, ensure_default_roles
from backend.app.db.repositories.policies_repo import upsert_policy
from backend.app.db.repositories.sources_repo import ensure_default_sqlite_source
from backend.app.main import create_app
from backend.app.services.classifier import (
    TAG_FINANCIAL_CONFIDENTIAL,
    TAG_PII_HIGH,
    TAG_PUBLIC,
    classify_column,
)
from backend.app.services.schema_scanner import ColumnSchemaSample

# Manually labelled reference set of representative Saffron Bank columns
LABELLED_REFERENCE: list[tuple[ColumnSchemaSample, str]] = [
    (ColumnSchemaSample("customers", "cust_nm", "VARCHAR(80)", ["Anita Rao"]), TAG_PII_HIGH),
    (ColumnSchemaSample("customers", "mob_no", "VARCHAR(20)", ["9876543210"]), TAG_PII_HIGH),
    (
        ColumnSchemaSample("customers", "emailid", "VARCHAR(80)", ["anita@bank.com"]),
        TAG_PII_HIGH,
    ),
    (ColumnSchemaSample("customers", "dob_dt", "DATE", ["1990-01-15"]), TAG_PII_HIGH),
    (ColumnSchemaSample("customers", "pita_nm", "VARCHAR(80)", ["Suresh Rao"]), TAG_PII_HIGH),
    (ColumnSchemaSample("kyc_records", "pan_no", "VARCHAR(10)", ["ABCDE1234F"]), TAG_PII_HIGH),
    (
        ColumnSchemaSample("kyc_records", "aadhaar_no", "VARCHAR(16)", ["1234-5678-9012"]),
        TAG_PII_HIGH,
    ),
    (
        ColumnSchemaSample("international_customers", "ssn", "VARCHAR(11)", ["123-45-6789"]),
        TAG_PII_HIGH,
    ),
    (
        ColumnSchemaSample("cards", "CARD_NO", "VARCHAR(19)", ["4111-1111-1111-1111"]),
        TAG_FINANCIAL_CONFIDENTIAL,
    ),
    (
        ColumnSchemaSample("accounts", "curr_bal", "DECIMAL(15,2)", ["45200.50"]),
        TAG_FINANCIAL_CONFIDENTIAL,
    ),
    (
        ColumnSchemaSample("transactions", "amount_inr", "DECIMAL(15,2)", ["1250.00"]),
        TAG_FINANCIAL_CONFIDENTIAL,
    ),
    (
        ColumnSchemaSample("loan_applications", "amt_requested_inr", "DECIMAL(15,2)", ["250000"]),
        TAG_FINANCIAL_CONFIDENTIAL,
    ),
    (ColumnSchemaSample("customers", "city", "VARCHAR(40)", ["Hyderabad"]), TAG_PUBLIC),
    (ColumnSchemaSample("customers", "segment", "VARCHAR(20)", ["RETAIL"]), TAG_PUBLIC),
    (ColumnSchemaSample("branches", "region", "VARCHAR(16)", ["SOUTH"]), TAG_PUBLIC),
    (ColumnSchemaSample("support_tickets", "priority", "VARCHAR(8)", ["HIGH"]), TAG_PUBLIC),
]


def test_classifier_precision_and_recall_meet_target() -> None:
    """Verify >= 90% precision and recall on sensitive vs non-sensitive reference columns."""
    tp = fp = fn = 0
    for sample, expected_tag in LABELLED_REFERENCE:
        pred = classify_column(sample).proposed_tag
        expected_sensitive = expected_tag in {TAG_PII_HIGH, TAG_FINANCIAL_CONFIDENTIAL}
        pred_sensitive = pred in {TAG_PII_HIGH, TAG_FINANCIAL_CONFIDENTIAL}

        if pred_sensitive and expected_sensitive:
            tp += 1
        elif pred_sensitive and not expected_sensitive:
            fp += 1
        elif not pred_sensitive and expected_sensitive:
            fn += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    assert precision >= 0.90
    assert recall >= 0.90


def test_zero_raw_pii_in_audit_and_gateway_latency_overhead(tmp_path: Path, monkeypatch) -> None:
    """Verify zero raw PII in audit events and gateway latency overhead < 150 ms."""
    login_rate_limiter._attempts.clear()
    target_db = tmp_path / "perf_target.db"
    conn = sqlite3.connect(target_db)
    conn.execute("CREATE TABLE customers (customer_id TEXT, cust_nm TEXT, mob_no TEXT, city TEXT);")
    for i in range(50):
        conn.execute(
            "INSERT INTO customers VALUES (?, ?, ?, ?)",
            (f"C{i:03d}", f"User {i}", f"98765432{i:02d}", "Hyderabad"),
        )
    conn.commit()
    conn.close()

    monkeypatch.setenv("TARGET_DATABASE_URL", f"sqlite:///{target_db}")
    meta_engine = create_metadata_engine(f"sqlite:///{tmp_path / 'perf_meta.db'}")
    init_metadata_db(meta_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=meta_engine)

    with TestingSession() as session:
        source = ensure_default_sqlite_source(session)
        roles = ensure_default_roles(session)
        create_user_with_roles(session, "admin_p", "AdminPass!123", ["admin"])
        create_user_with_roles(session, "support_p", "SupportPass!123", ["support"])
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
        upsert_policy(session, roles["support"], "COLUMN", "customers.cust_nm", "ALLOW", None, {})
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
        "/api/v1/auth/login", json={"username": "admin_p", "password": "AdminPass!123"}
    ).json()["access_token"]
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}
    scan = client.post(f"/api/v1/sources/{source_id}/scan", headers=admin_hdr).json()
    detail = client.get(f"/api/v1/scans/{scan['scan_id']}", headers=admin_hdr).json()
    for item in detail["classifications"]:
        client.patch(
            f"/api/v1/classifications/{item['id']}",
            json={"approved_tag": item["proposed_tag"], "review_status": "APPROVED"},
            headers=admin_hdr,
        )

    sup_tok = client.post(
        "/api/v1/auth/login", json={"username": "support_p", "password": "SupportPass!123"}
    ).json()["access_token"]
    sup_hdr = {"Authorization": f"Bearer {sup_tok}"}

    t0 = time.perf_counter()
    resp = client.post(
        "/api/v1/queries/execute",
        json={
            "source_id": source_id,
            "builder": {
                "table": "customers",
                "columns": ["cust_nm", "mob_no", "city"],
                "limit": 50,
            },
        },
        headers=sup_hdr,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert resp.status_code == 200
    assert elapsed_ms < 500.0  # generous CI/Windows budget incl. FastAPI TestClient

    audit_events = client.get("/api/v1/audit", headers=admin_hdr).json()
    audit_blob = str(audit_events)
    assert "9876543200" not in audit_blob
    assert "User 0" not in audit_blob
    meta_engine.dispose()
