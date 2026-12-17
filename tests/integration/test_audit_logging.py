"""Integration and security tests for fail-closed audit logging and /api/v1/audit."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.app.core.security import login_rate_limiter
from backend.app.db.metadata_engine import create_metadata_engine, get_metadata_db, init_metadata_db
from backend.app.db.metadata_models import MaskingPolicy
from backend.app.db.repositories.auth_repo import create_user_with_roles, ensure_default_roles
from backend.app.main import create_app
from backend.app.services.audit_service import AuditWriteError, record_audit_event


@pytest.fixture()
def audit_client(tmp_path: Path):
    """Create isolated Metadata DB with admin, auditor, and support users."""
    login_rate_limiter._attempts.clear()
    meta_engine = create_metadata_engine(f"sqlite:///{tmp_path / 'meta.db'}")
    init_metadata_db(meta_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=meta_engine)

    with TestingSession() as session:
        ensure_default_roles(session)
        create_user_with_roles(session, "admin_aud", "AdminPass!123", ["admin"])
        create_user_with_roles(session, "auditor_aud", "AuditorPass!123", ["auditor"])
        create_user_with_roles(session, "support_aud", "SupportPass!123", ["support"])

    app = create_app()

    def _override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_metadata_db] = _override_db
    yield TestClient(app), TestingSession
    meta_engine.dispose()


def _login(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_policy_change_is_audited_and_auditor_can_inspect(audit_client) -> None:
    """Admin policy change creates an audit row; auditor can read it; support gets 403."""
    client, _ = audit_client
    admin_tok = _login(client, "admin_aud", "AdminPass!123")
    auditor_tok = _login(client, "auditor_aud", "AuditorPass!123")
    support_tok = _login(client, "support_aud", "SupportPass!123")

    policy_resp = client.post(
        "/api/v1/policies",
        json={
            "role_name": "support",
            "target_type": "TAG",
            "target_value": "PII_HIGH",
            "action": "MASK",
            "method": "REDACT",
        },
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert policy_resp.status_code == 201

    # Support is forbidden from /api/v1/audit
    sup_resp = client.get("/api/v1/audit", headers={"Authorization": f"Bearer {support_tok}"})
    assert sup_resp.status_code == 403

    # Auditor can read and filter audit events
    aud_resp = client.get(
        "/api/v1/audit?decision=ADMIN_POLICY_CHANGE",
        headers={"Authorization": f"Bearer {auditor_tok}"},
    )
    assert aud_resp.status_code == 200
    events = aud_resp.json()
    assert len(events) == 1
    assert events[0]["actor"] == "admin_aud"
    assert events[0]["decision"] == "ADMIN_POLICY_CHANGE"
    assert len(events[0]["query_fingerprint"]) == 64


def test_audit_service_fails_closed_on_db_error(audit_client) -> None:
    """Simulated DB failure in record_audit_event raises AuditWriteError (fail-closed)."""
    _, TestingSession = audit_client

    class BrokenSession:
        def add(self, _obj):
            raise RuntimeError("disk full")

        def rollback(self):
            pass

    with pytest.raises(AuditWriteError):
        record_audit_event(
            BrokenSession(),  # type: ignore[arg-type]
            actor="support_aud",
            roles=["support"],
            source_name="saffron_bank_sqlite",
            query_or_action="SELECT city FROM customers",
            tables_columns={"customers": ["city"]},
            decision="ALLOWED",
            masking_actions={"city": "ALLOW"},
        )


def test_policy_write_rolls_back_when_audit_fails(audit_client, monkeypatch) -> None:
    """If audit logging fails during policy upsert, the policy write must roll back."""
    client, TestingSession = audit_client
    admin_tok = _login(client, "admin_aud", "AdminPass!123")

    def _boom(*_args, **_kwargs):
        raise AuditWriteError("audit storage unavailable")

    monkeypatch.setattr("backend.app.api.v1.policies.record_audit_event", _boom)

    resp = client.post(
        "/api/v1/policies",
        json={
            "role_name": "analyst",
            "target_type": "TAG",
            "target_value": "PII_HIGH",
            "action": "MASK",
            "method": "REDACT",
        },
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert resp.status_code == 503

    with TestingSession() as db:
        assert db.query(MaskingPolicy).count() == 0
