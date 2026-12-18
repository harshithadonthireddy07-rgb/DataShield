"""Thin HTTP client for communicating exclusively with the DataShield FastAPI backend."""

import os
from typing import Any

import httpx


def _resolve_default_api_url() -> str:
    """Resolve backend API URL from environment or Streamlit Cloud secrets."""
    env_url = os.getenv("DATASHIELD_API_URL")
    if env_url:
        return env_url.rstrip("/")
    try:
        import streamlit as st

        secret_url = st.secrets.get("DATASHIELD_API_URL")
        if secret_url:
            return str(secret_url).rstrip("/")
    except Exception:
        pass
    return "http://127.0.0.1:8000"


DEFAULT_API_URL = _resolve_default_api_url()


class APIError(RuntimeError):
    """Raised when the FastAPI backend returns a non-2xx response or is unreachable."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class DataShieldClient:
    """Stateless HTTP wrapper around DataShield /api/v1 endpoints."""

    def __init__(self, base_url: str = DEFAULT_API_URL, token: str | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=60.0) as client:
                resp = client.request(method, url, headers=self._headers(), **kwargs)
        except httpx.RequestError as exc:
            raise APIError(503, f"Cannot reach DataShield backend at {self.base_url}.") from exc

        if resp.status_code >= 400:
            try:
                detail = resp.json().get("detail", resp.text)
            except Exception:
                detail = resp.text or f"HTTP {resp.status_code}"
            raise APIError(resp.status_code, str(detail))
        return resp.json()

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    def login(self, username: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/auth/login",
            json={"username": username, "password": password},
        )

    def me(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/me")

    def list_sources(self) -> list[dict[str, Any]]:
        return self._request("GET", "/api/v1/sources")

    def test_source(self, source_id: int) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/sources/{source_id}/test")

    def scan_source(self, source_id: int) -> dict[str, Any]:
        return self._request("POST", f"/api/v1/sources/{source_id}/scan")

    def list_scans(
        self,
        source_id: int | None = None,
        status: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": limit}
        if source_id is not None:
            params["source_id"] = source_id
        if status:
            params["status"] = status
        return self._request("GET", "/api/v1/scans", params=params)

    def get_scan(self, scan_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/scans/{scan_id}")

    def compare_scans(self, base_scan_id: int, target_scan_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/scans/{base_scan_id}/compare/{target_scan_id}")

    def bulk_approve_scan(self, scan_id: int, min_confidence: float = 0.80) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/scans/{scan_id}/bulk-approve",
            json={"min_confidence": min_confidence},
        )

    def review_classification(
        self,
        classification_id: int,
        approved_tag: str,
        review_status: str = "APPROVED",
    ) -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/api/v1/classifications/{classification_id}",
            json={"approved_tag": approved_tag, "review_status": review_status},
        )

    def list_policies(self, role_name: str | None = None) -> list[dict[str, Any]]:
        params = {"role_name": role_name} if role_name else None
        return self._request("GET", "/api/v1/policies", params=params)

    def upsert_policy(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/policies", json=payload)

    def simulate_policy(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/policies/simulate", json=payload)

    def verify_policy(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/policies/verify", json=payload)

    def list_query_templates(self) -> list[dict[str, Any]]:
        return self._request("GET", "/api/v1/queries/templates")

    def execute_query(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/queries/execute", json=payload)

    def list_audit_events(
        self,
        actor: str | None = None,
        decision: str | None = None,
        source_name: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": limit}
        if actor:
            params["actor"] = actor
        if decision:
            params["decision"] = decision
        if source_name:
            params["source_name"] = source_name
        return self._request("GET", "/api/v1/audit", params=params)
