"""End-to-end integration tests for Secure Query Gateway (TASK-018) & Simulator (TASK-024)."""

import hashlib
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.app.core.security import login_rate_limiter
from backend.app.db.metadata_engine import create_metadata_engine, get_metadata_db, init_metadata_db
from backend.app.db.repositories.auth_repo import create_user_with_roles, ensure_default_roles
from backend.app.db.repositories.policies_repo import upsert_policy
from backend.app.db.repositories.sources_repo import ensure_default_sqlite_source
from backend.app.main import create_app


def _table_digest(db_path: Path, table: str) -> str:
    conn = sqlite3.connect(db_path)
    rows = conn.execute(f'SELECT * FROM "{table}"').fetchall()
    conn.close()
    return hashlib.sha256(repr(rows).encode("utf-8")).hexdigest()


@pytest.fixture()
def gateway_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Set up isolated target DB + metadata DB + seeded users, classifications, and policies."""
    login_rate_limiter._attempts.clear()
    target_db = tmp_path / "target_bank.db"
    conn = sqlite3.connect(target_db)
    conn.execute(
        "CREATE TABLE customers ("
        "customer_id TEXT, cust_nm TEXT, mob_no TEXT, emailid TEXT, city TEXT, segment TEXT);"
    )
    conn.execute(
        "INSERT INTO customers VALUES "
        "('C001', 'Anita Rao', '9876543210', 'anita.rao@bank.com', 'Hyderabad', 'RETAIL');"
    )
    conn.execute(
        "CREATE TABLE accounts (account_no TEXT, customer_id TEXT, curr_bal REAL);"
    )
    conn.execute("INSERT INTO accounts VALUES ('ACC001', 'C001', 45200.50);")
    conn.commit()
    conn.close()

    monkeypatch.setenv("TARGET_DATABASE_URL", f"sqlite:///{target_db}")
    meta_engine = create_metadata_engine(f"sqlite:///{tmp_path / 'meta.db'}")
    init_metadata_db(meta_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=meta_engine)

    with TestingSession() as session:
        source = ensure_default_sqlite_source(session)
        roles = ensure_default_roles(session)
        create_user_with_roles(session, "admin_gw", "AdminPass!123", ["admin"])
        create_user_with_roles(session, "support_gw", "SupportPass!123", ["support"])
        create_user_with_roles(session, "analyst_gw", "AnalystPass!123", ["analyst"])
        create_user_with_roles(session, "auditor_gw", "AuditorPass!123", ["auditor"])

        # Support policies
        upsert_policy(session, roles["support"], "TAG", "PUBLIC", "ALLOW", None, {})
        upsert_policy(session, roles["support"], "COLUMN", "customers.cust_nm", "ALLOW", None, {})
        upsert_policy(
            session,
            roles["support"],
            "COLUMN",
            "customers.mob_no",
            "MASK",
            "PARTIAL_MASK",
            {"type": "phone"},
        )
        upsert_policy(
            session,
            roles["support"],
            "COLUMN",
            "customers.emailid",
            "MASK",
            "PARTIAL_MASK",
            {"type": "email"},
        )
        upsert_policy(
            session,
            roles["support"],
            "TAG",
            "FINANCIAL_CONFIDENTIAL",
            "DENY",
            None,
            {},
        )

        # Analyst policies
        upsert_policy(session, roles["analyst"], "TAG", "PUBLIC", "ALLOW", None, {})
        upsert_policy(
            session,
            roles["analyst"],
            "TAG",
            "PII_HIGH",
            "MASK",
            "HMAC_PSEUDONYM",
            {},
        )
        upsert_policy(
            session,
            roles["analyst"],
            "TAG",
            "FINANCIAL_CONFIDENTIAL",
            "MASK",
            "NUMERIC_BUCKET",
            {"step": 10000},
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

    # Run discovery & approve classifications as admin
    admin_tok = client.post(
        "/api/v1/auth/login", json={"username": "admin_gw", "password": "AdminPass!123"}
    ).json()["access_token"]
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}

    scan = client.post(f"/api/v1/sources/{source_id}/scan", headers=admin_hdr).json()
    detail = client.get(f"/api/v1/scans/{scan['scan_id']}", headers=admin_hdr).json()
    for item in detail["classifications"]:
        # Leave accounts.account_no unreviewed to test default-DENY on unreviewed columns
        if item["table_name"] == "accounts" and item["column_name"] == "account_no":
            continue
        client.patch(
            f"/api/v1/classifications/{item['id']}",
            json={"approved_tag": item["proposed_tag"], "review_status": "APPROVED"},
            headers=admin_hdr,
        )

    yield client, source_id, target_db, admin_hdr
    meta_engine.dispose()


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_role_based_masking_e2e_and_source_integrity(gateway_env) -> None:
    """Support and Analyst receive differently masked outputs; source DB remains untouched."""
    client, source_id, target_db, _ = gateway_env
    before_cust = _table_digest(target_db, "customers")
    before_acct = _table_digest(target_db, "accounts")

    sup_hdr = _login(client, "support_gw", "SupportPass!123")
    ana_hdr = _login(client, "analyst_gw", "AnalystPass!123")

    # Templates endpoint works
    tmpls = client.get("/api/v1/queries/templates", headers=sup_hdr)
    assert tmpls.status_code == 200
    assert len(tmpls.json()) >= 4

    # Same template query under Support vs Analyst
    sup_resp = client.post(
        "/api/v1/queries/execute",
        json={"source_id": source_id, "template_id": "customer_contact_summary"},
        headers=sup_hdr,
    )
    assert sup_resp.status_code == 200
    sup_row = sup_resp.json()["rows"][0]
    assert sup_row["cust_nm"] == "Anita Rao"
    assert sup_row["mob_no"] == "98XXXXXX10"
    assert sup_row["emailid"] == "a***@bank.com"
    assert sup_row["city"] == "Hyderabad"

    ana_resp = client.post(
        "/api/v1/queries/execute",
        json={"source_id": source_id, "template_id": "customer_contact_summary"},
        headers=ana_hdr,
    )
    assert ana_resp.status_code == 200
    ana_row = ana_resp.json()["rows"][0]
    assert ana_row["cust_nm"].startswith("ps_")
    assert ana_row["mob_no"].startswith("ps_")
    assert ana_row["emailid"].startswith("ps_")
    assert ana_row["city"] == "Hyderabad"

    # Constrained builder works for Analyst on curr_bal (NUMERIC_BUCKET)
    bal_resp = client.post(
        "/api/v1/queries/execute",
        json={
            "source_id": source_id,
            "builder": {"table": "accounts", "columns": ["curr_bal"], "limit": 10},
        },
        headers=ana_hdr,
    )
    assert bal_resp.status_code == 200
    assert bal_resp.json()["rows"][0]["curr_bal"] == "40000-50000"

    # Verify source DB was never modified
    assert _table_digest(target_db, "customers") == before_cust
    assert _table_digest(target_db, "accounts") == before_acct


def test_denied_query_and_unreviewed_column_are_audited(gateway_env) -> None:
    """Denied queries, unreviewed columns, and auditor execution attempts are blocked & audited."""
    client, source_id, _, _ = gateway_env
    sup_hdr = _login(client, "support_gw", "SupportPass!123")
    aud_hdr = _login(client, "auditor_gw", "AuditorPass!123")

    # Support denied on FINANCIAL_CONFIDENTIAL curr_bal
    deny_resp = client.post(
        "/api/v1/queries/execute",
        json={
            "source_id": source_id,
            "builder": {"table": "accounts", "columns": ["curr_bal"], "limit": 5},
        },
        headers=sup_hdr,
    )
    assert deny_resp.status_code == 403

    # Unreviewed accounts.account_no defaults to DENY even for Analyst
    unrev_resp = client.post(
        "/api/v1/queries/execute",
        json={
            "source_id": source_id,
            "builder": {"table": "accounts", "columns": ["account_no"], "limit": 5},
        },
        headers=_login(client, "analyst_gw", "AnalystPass!123"),
    )
    assert unrev_resp.status_code == 403

    # Auditor cannot execute queries
    aud_exec = client.post(
        "/api/v1/queries/execute",
        json={"source_id": source_id, "template_id": "customer_contact_summary"},
        headers=aud_hdr,
    )
    assert aud_exec.status_code == 403

    # Auditor sees DENIED audit events without raw PII
    audit_resp = client.get("/api/v1/audit?decision=DENIED", headers=aud_hdr)
    assert audit_resp.status_code == 200
    events = audit_resp.json()
    assert len(events) >= 2
    assert "9876543210" not in str(events)


def test_policy_simulator_compares_roles_side_by_side(gateway_env) -> None:
    """POST /api/v1/policies/simulate returns per-role masked previews."""
    client, source_id, _, admin_hdr = gateway_env
    sim_resp = client.post(
        "/api/v1/policies/simulate",
        json={
            "source_id": source_id,
            "table_name": "customers",
            "roles": ["support", "analyst"],
        },
        headers=admin_hdr,
    )
    assert sim_resp.status_code == 200
    data = sim_resp.json()
    assert data["table_name"] == "customers"
    by_col = {row["column"]: row for row in data["comparisons"]}
    assert by_col["mob_no"]["support_output"] == "98XXXXXX10"
    assert by_col["mob_no"]["analyst_output"].startswith("ps_")

    scan_audits = client.get(
        "/api/v1/audit?decision=ADMIN_DISCOVERY_SCAN", headers=admin_hdr
    ).json()
    assert len(scan_audits) >= 1
    sim_audits = client.get(
        "/api/v1/audit?decision=ADMIN_POLICY_SIMULATION", headers=admin_hdr
    ).json()
    assert len(sim_audits) >= 1


def test_raw_sql_rejected_by_default_and_sqlite_timeout_enforced(gateway_env) -> None:
    """Direct payload.sql is rejected when allow_raw_sql=False; SQLite deadline aborts slow SQL."""
    from sqlalchemy import text
    from sqlalchemy.exc import OperationalError

    from backend.app.db.target_engine import create_readonly_target_engine, sqlite_query_deadline

    client, source_id, target_db, _ = gateway_env
    sup_hdr = _login(client, "support_gw", "SupportPass!123")

    raw_resp = client.post(
        "/api/v1/queries/execute",
        json={"source_id": source_id, "sql": "SELECT city FROM customers"},
        headers=sup_hdr,
    )
    assert raw_resp.status_code == 400
    assert "Direct raw SQL is disabled" in raw_resp.json()["detail"]

    eng = create_readonly_target_engine(f"sqlite:///{target_db}", timeout_seconds=1)
    try:
        with eng.connect() as conn:
            with pytest.raises(OperationalError):
                with sqlite_query_deadline(conn, timeout_seconds=0.01):
                    conn.execute(
                        text(
                            "WITH RECURSIVE cnt(x) AS "
                            "(SELECT 1 UNION ALL SELECT x+1 FROM cnt WHERE x < 5000000) "
                            "SELECT COUNT(*) FROM cnt"
                        )
                    ).fetchall()
    finally:
        eng.dispose()
