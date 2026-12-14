"""API router for managing role-based masking policies."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.api.v1.auth import require_roles
from backend.app.db.metadata_engine import get_metadata_db
from backend.app.db.metadata_models import Role, User
from backend.app.db.repositories.policies_repo import list_policies, upsert_policy
from backend.app.schemas.policies import PolicyRead, PolicyUpsertRequest
from backend.app.services.audit_service import AuditWriteError, record_audit_event

router = APIRouter(prefix="/api/v1/policies", tags=["policies"])


@router.get("", response_model=list[PolicyRead])
def get_policies(
    role_name: str | None = Query(default=None),
    db: Session = Depends(get_metadata_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[PolicyRead]:
    """List configured masking policies (Admin only)."""
    policies = list_policies(db, role_name=role_name)
    return [
        PolicyRead(
            id=p.id,
            role_id=p.role_id,
            role_name=p.role.role_name,
            target_type=p.target_type,
            target_value=p.target_value,
            action=p.action,
            method=p.method,
            params_json=p.params_json,
            priority=p.priority,
            enabled=p.enabled,
        )
        for p in policies
    ]


@router.post("", response_model=PolicyRead, status_code=status.HTTP_201_CREATED)
def create_or_update_policy(
    payload: PolicyUpsertRequest,
    db: Session = Depends(get_metadata_db),
    admin_user: User = Depends(require_roles("admin")),
) -> PolicyRead:
    """Create or update a role-based masking policy (Admin only)."""
    if payload.action == "MASK" and not payload.method:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A masking method is required when action is MASK.",
        )

    role = db.query(Role).filter(Role.role_name == payload.role_name).first()
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role '{payload.role_name}' not found.",
        )

    policy = upsert_policy(
        db=db,
        role=role,
        target_type=payload.target_type,
        target_value=payload.target_value,
        action=payload.action,
        method=payload.method,
        params=payload.params,
        priority=payload.priority,
        enabled=payload.enabled,
    )
    try:
        record_audit_event(
            db,
            actor=admin_user.username,
            roles=[r.role_name for r in admin_user.roles],
            source_name="metadata",
            query_or_action=f"POLICY_UPSERT:{role.role_name}:{payload.target_type}:{payload.target_value}",
            tables_columns={"policy_target": [payload.target_value]},
            decision="ADMIN_POLICY_CHANGE",
            masking_actions={"action": payload.action, "method": payload.method},
        )
    except AuditWriteError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    return PolicyRead(
        id=policy.id,
        role_id=policy.role_id,
        role_name=role.role_name,
        target_type=policy.target_type,
        target_value=policy.target_value,
        action=policy.action,
        method=policy.method,
        params_json=policy.params_json,
        priority=policy.priority,
        enabled=policy.enabled,
    )
