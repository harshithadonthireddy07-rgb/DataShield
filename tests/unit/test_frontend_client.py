"""Unit and architectural-boundary tests for the Streamlit frontend."""

import ast
from pathlib import Path

from frontend.components.api_client import DataShieldClient


def test_frontend_never_imports_sqlalchemy_or_backend_db() -> None:
    """Presentation layer must never import sqlalchemy or backend.app.db directly."""
    frontend_files = list(Path("frontend").rglob("*.py"))
    assert len(frontend_files) >= 9

    for py_file in frontend_files:
        source = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("sqlalchemy"), f"{py_file} imports sqlalchemy"
                    assert not alias.name.startswith("backend.app.db"), (
                        f"{py_file} imports backend.app.db"
                    )
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("sqlalchemy"), f"{py_file} imports sqlalchemy"
                assert not node.module.startswith("backend.app.db"), (
                    f"{py_file} imports backend.app.db"
                )


def test_datashield_client_headers() -> None:
    """DataShieldClient attaches Bearer token only when provided."""
    anon = DataShieldClient(base_url="http://127.0.0.1:8000")
    assert "Authorization" not in anon._headers()

    authed = DataShieldClient(base_url="http://127.0.0.1:8000", token="jwt-abc")
    assert authed._headers()["Authorization"] == "Bearer jwt-abc"
