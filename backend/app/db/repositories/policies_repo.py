"""Repository helpers for masking policy CRUD."""

import json

from sqlalchemy.orm import Session

from backend.app.db.metadata_models import MaskingPolicy, Role


def list_policies(db: Session, role_name: str | None = None) -> list[MaskingPolicy]:
    """List masking policies, optionally filtered by role name."""
    query = db.query(MaskingPolicy).join(Role)
    if role_name:
        query = query.filter(Role.role_name == role_name)
    return list(query.order_by(MaskingPolicy.priority.asc(), MaskingPolicy.id.asc()).all())


def upsert_policy(
    db: Session,
    role: Role,
    target_type: str,
    target_value: str,
    action: str,
    method: str | None,
    params: dict,
    priority: int = 100,
    enabled: bool = True,
    commit: bool = True,
) -> MaskingPolicy:
    """Create or update a masking policy for a (role, target_type, target_value)."""
    existing = (
        db.query(MaskingPolicy)
        .filter(
            MaskingPolicy.role_id == role.id,
            MaskingPolicy.target_type == target_type,
            MaskingPolicy.target_value == target_value,
        )
        .first()
    )
    params_str = json.dumps(params)
    if existing is None:
        policy = MaskingPolicy(
            role_id=role.id,
            target_type=target_type,
            target_value=target_value,
            action=action,
            method=method,
            params_json=params_str,
            priority=priority,
            enabled=enabled,
        )
        db.add(policy)
        if commit:
            db.commit()
            db.refresh(policy)
        else:
            db.flush()
        return policy

    existing.action = action
    existing.method = method
    existing.params_json = params_str
    existing.priority = priority
    existing.enabled = enabled
    if commit:
        db.commit()
        db.refresh(existing)
    else:
        db.flush()
    return existing
