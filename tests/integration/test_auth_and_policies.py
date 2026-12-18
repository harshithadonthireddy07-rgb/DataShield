"""Integration tests for Argon2id auth, JWT, rate limiting, RBAC, and /api/v1/policies."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from backend.app.core.security import create_access_token, login_rate_limiter
from backend.app.db.metadata_engine import create_metadata_engine, get_metadata_db, init_metadata_db
from backend.app.db.repositories.auth_repo import create_user_with_roles, ensure_default_roles
from backend.app.main import create_app


@pytest.fixture()
def auth_client(tmp_path: Path):
    """Create isolated Metadata DB with seeded admin and support users."""
    login_rate_limiter._attempts.clear()
    meta_engine = create_metadata_engine(f"sqlite:///{tmp_path / 'meta.db'}")
    init_metadata_db(meta_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=meta_engine)

    with TestingSession() as session:
        ensure_default_roles(session)
        create_user_with_roles(session, "admin_user", "AdminPass!123", ["admin"])
        create_user_with_roles(session, "support_user", "SupportPass!123", ["support"])
        create_user_with_roles(session, "auditor_user", "AuditorPass!123", ["auditor"])

    app = create_app()

    def _override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_metadata_db] = _override_db
    yield TestClient(app)
    meta_engine.dispose()


def _login(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_login_me_and_invalid_token_rejected(auth_client: TestClient) -> None:
    """Valid login returns JWT; /me resolves server-side roles; bad tokens return 401."""
    token = _login(auth_client, "support_user", "SupportPass!123")
    me_resp = auth_client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {token}", "X-Role": "admin"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["roles"] == ["support"]

    bad_resp = auth_client.get("/api/v1/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert bad_resp.status_code == 401

    expired = create_access_token("support_user", expires_minutes=-5)
    exp_resp = auth_client.get("/api/v1/me", headers={"Authorization": f"Bearer {expired}"})
    assert exp_resp.status_code == 401


def test_login_rate_limiting(auth_client: TestClient) -> None:
    """Repeated failed logins trigger 429 Too Many Requests."""
    for _ in range(5):
        resp = auth_client.post(
            "/api/v1/auth/login",
            json={"username": "admin_user", "password": "wrong"},
        )
        assert resp.status_code == 401

    blocked = auth_client.post(
        "/api/v1/auth/login",
        json={"username": "admin_user", "password": "wrong"},
    )
    assert blocked.status_code == 429


def test_policies_crud_admin_only(auth_client: TestClient) -> None:
    """Admin can create/list policies; non-admins (support, auditor) receive 403."""
    support_token = _login(auth_client, "support_user", "SupportPass!123")
    auditor_token = _login(auth_client, "auditor_user", "AuditorPass!123")
    admin_token = _login(auth_client, "admin_user", "AdminPass!123")

    payload = {
        "role_name": "support",
        "target_type": "TAG",
        "target_value": "PII_HIGH",
        "action": "MASK",
        "method": "PARTIAL_MASK",
        "params": {"type": "phone"},
    }

    for tok in (support_token, auditor_token):
        r = auth_client.post(
            "/api/v1/policies",
            json=payload,
            headers={"Authorization": f"Bearer {tok}"},
        )
        assert r.status_code == 403

    create_resp = auth_client.post(
        "/api/v1/policies",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert create_resp.status_code == 201
    assert create_resp.json()["role_name"] == "support"

    list_resp = auth_client.get(
        "/api/v1/policies",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1


def test_policy_verify_endpoint_enforces_rbac_and_checks(auth_client: TestClient) -> None:
    """POST /api/v1/policies/verify requires admin and returns pass/fail security checks."""
    admin_token = _login(auth_client, "admin_user", "AdminPass!123")
    support_token = _login(auth_client, "support_user", "SupportPass!123")

    valid_payload = {
        "role_name": "support",
        "target_type": "TAG",
        "target_value": "PII_HIGH",
        "action": "MASK",
        "method": "PARTIAL_MASK",
        "params": {"type": "phone"},
    }
    forbidden = auth_client.post(
        "/api/v1/policies/verify",
        json=valid_payload,
        headers={"Authorization": f"Bearer {support_token}"},
    )
    assert forbidden.status_code == 403

    ok_resp = auth_client.post(
        "/api/v1/policies/verify",
        json=valid_payload,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert ok_resp.status_code == 200
    assert ok_resp.json()["passed"] is True
    assert ok_resp.json()["preview"]["masked_output"] == "98XXXXXX10"

    bad_auditor = auth_client.post(
        "/api/v1/policies/verify",
        json={
            "role_name": "auditor",
            "target_type": "TAG",
            "target_value": "PUBLIC",
            "action": "ALLOW",
            "method": None,
            "params": {},
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert bad_auditor.status_code == 200
    assert bad_auditor.json()["passed"] is False
