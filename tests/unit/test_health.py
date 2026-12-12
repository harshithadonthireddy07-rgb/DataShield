"""Unit tests for FastAPI core, health endpoint, and logging hygiene."""

from fastapi.testclient import TestClient

from backend.app.core.config import get_settings
from backend.app.main import create_app


def test_health_endpoint_returns_ok() -> None:
    """GET /health returns 200 OK with expected service metadata."""
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "DataShield"


def test_settings_cors_origin_list() -> None:
    """CORS origins string parses into a trimmed list."""
    settings = get_settings()
    origins = settings.cors_origin_list
    assert isinstance(origins, list)
    assert "http://localhost:8501" in origins
