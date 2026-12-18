"""Unit and architectural-boundary tests for the redesigned Streamlit frontend."""

import ast
from pathlib import Path

from frontend.app import build_navigation_pages
from frontend.components.api_client import DataShieldClient
from frontend.components.schema_catalog import SAFFRON_TABLES
from frontend.components.ui import badge_html, tone_for_label


def test_frontend_never_imports_sqlalchemy_or_backend_db() -> None:
    """Presentation layer must never import sqlalchemy or backend.app.db directly."""
    frontend_files = list(Path("frontend").rglob("*.py"))
    assert len(frontend_files) >= 11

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


def test_role_filtered_navigation_groups() -> None:
    """Each role only receives its authorized navigation groups."""
    unauth = build_navigation_pages([])
    assert isinstance(unauth, list) and len(unauth) == 1

    admin_nav = build_navigation_pages(["admin"])
    assert isinstance(admin_nav, dict)
    assert "Governance" in admin_nav and len(admin_nav["Governance"]) == 5
    assert "Operations & Compliance" in admin_nav and len(admin_nav["Operations & Compliance"]) == 2

    support_nav = build_navigation_pages(["support"])
    assert isinstance(support_nav, dict)
    assert "Governance" not in support_nav
    assert len(support_nav["Operations & Compliance"]) == 1

    auditor_nav = build_navigation_pages(["auditor"])
    assert isinstance(auditor_nav, dict)
    assert "Governance" not in auditor_nav
    assert len(auditor_nav["Operations & Compliance"]) == 1


def test_ui_badges_escape_html_and_map_tones() -> None:
    """Status badges map semantic tones and escape untrusted characters."""
    assert tone_for_label("DENY") == "danger"
    assert tone_for_label("ALLOW") == "success"
    assert tone_for_label("PARTIAL_MASK") == "warning"
    rendered = badge_html("<script>alert(1)</script>", "danger")
    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered


def test_schema_catalog_covers_all_nine_tables() -> None:
    """UI schema catalog includes all 9 Saffron Bank tables."""
    assert len(SAFFRON_TABLES) == 9


def test_frontend_does_not_expose_demo_credentials() -> None:
    """Frontend UI must not contain pre-saved demo accounts or passwords."""
    forbidden_strings = (
        "Pre-Saved Demo Accounts",
        "Admin@123",
        "Support@123",
        "Analyst@123",
        "Auditor@123",
        "admin_demo",
        "support_demo",
        "analyst_demo",
        "auditor_demo",
    )
    for py_file in Path("frontend").rglob("*.py"):
        source = py_file.read_text(encoding="utf-8")
        for secret in forbidden_strings:
            assert secret not in source, f"{py_file} exposes demo credential string: {secret}"
