"""Idempotent demo seed script for DataShield Metadata DB."""

from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.db.metadata_engine import SessionLocal, init_metadata_db
from backend.app.db.repositories.auth_repo import (
    create_user_with_roles,
    ensure_default_roles,
    get_user_by_username,
)
from backend.app.db.repositories.policies_repo import upsert_policy
from backend.app.db.repositories.sources_repo import (
    ensure_default_sqlite_source,
    ensure_postgres_source,
)

DEMO_USERS = [
    ("admin_demo", "Admin@123", ["admin"]),
    ("support_demo", "Support@123", ["support"]),
    ("analyst_demo", "Analyst@123", ["analyst"]),
    ("auditor_demo", "Auditor@123", ["auditor"]),
]


def seed_demo_data(db: Session) -> None:
    """Seed default SQLite source, roles, demo users, and baseline policies idempotently."""
    ensure_default_sqlite_source(db)
    roles_map = ensure_default_roles(db)

    for username, password, role_names in DEMO_USERS:
        if get_user_by_username(db, username) is None:
            create_user_with_roles(db, username, password, role_names)

    # Baseline demo policies for admin, support & analyst
    baseline_policies = [
        ("admin", "TAG", "PUBLIC", "ALLOW", None, {}),
        ("admin", "TAG", "PII_HIGH", "MASK", "PARTIAL_MASK", {"type": "phone"}),
        ("admin", "TAG", "FINANCIAL_CONFIDENTIAL", "MASK", "NUMERIC_ROUND", {"nearest": 1000}),
        ("support", "TAG", "PUBLIC", "ALLOW", None, {}),
        ("support", "TAG", "PII_HIGH", "MASK", "PARTIAL_MASK", {"type": "phone"}),
        ("support", "COLUMN", "customers.cust_nm", "ALLOW", None, {}),
        ("support", "COLUMN", "cards.CARD_NO", "MASK", "PARTIAL_MASK", {"type": "card"}),
        (
            "support",
            "COLUMN",
            "support_tickets.ticket_text",
            "MASK",
            "PARTIAL_MASK",
            {"type": "text"},
        ),
        ("support", "TAG", "FINANCIAL_CONFIDENTIAL", "MASK", "REDACT", {}),
        ("analyst", "TAG", "PUBLIC", "ALLOW", None, {}),
        ("analyst", "TAG", "PII_HIGH", "MASK", "HMAC_PSEUDONYM", {}),
        ("analyst", "TAG", "FINANCIAL_CONFIDENTIAL", "MASK", "NUMERIC_BUCKET", {"step": 10000}),
    ]
    for role_name, target_type, target_value, action, method, params in baseline_policies:
        upsert_policy(
            db=db,
            role=roles_map[role_name],
            target_type=target_type,
            target_value=target_value,
            action=action,
            method=method,
            params=params,
        )


def main() -> None:
    """Initialize metadata DB and populate demo records."""
    init_metadata_db()
    with SessionLocal() as db:
        seed_demo_data(db)
        if get_settings().postgres_target_database_url:
            ensure_postgres_source(db)
    print("Seeded DataShield demo source, roles, users, and baseline policies.")


if __name__ == "__main__":
    main()
