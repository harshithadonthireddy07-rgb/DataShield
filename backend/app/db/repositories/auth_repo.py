"""Repository helpers for users, roles, and RBAC seeding."""

from sqlalchemy.orm import Session

from backend.app.core.security import hash_password
from backend.app.db.metadata_models import Role, User

DEFAULT_ROLES = {
    "admin": "Data-security administrator (sources, scans, classifications, policies, audits)",
    "support": "Customer support agent (masked contact/card details for complaint resolution)",
    "analyst": "Data analyst (pseudonymised/bucketed financial trends)",
    "auditor": "Compliance auditor (read-only audit explorer, no raw PII)",
}


def get_user_by_username(db: Session, username: str) -> User | None:
    """Fetch a user by username."""
    return db.query(User).filter(User.username == username).first()


def ensure_default_roles(db: Session) -> dict[str, Role]:
    """Ensure the four standard DataShield roles exist in metadata DB."""
    roles_map: dict[str, Role] = {}
    for role_name, desc in DEFAULT_ROLES.items():
        role = db.query(Role).filter(Role.role_name == role_name).first()
        if role is None:
            role = Role(role_name=role_name, description=desc)
            db.add(role)
            db.flush()
        roles_map[role_name] = role
    db.commit()
    return roles_map


def create_user_with_roles(
    db: Session,
    username: str,
    plain_password: str,
    role_names: list[str],
    is_active: bool = True,
) -> User:
    """Create a user with Argon2id password hash and assigned roles."""
    roles_map = ensure_default_roles(db)
    user = User(
        username=username,
        password_hash=hash_password(plain_password),
        is_active=is_active,
    )
    for rname in role_names:
        if rname not in roles_map:
            raise ValueError(f"Unknown role: {rname}")
        user.roles.append(roles_map[rname])
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
