"""API router for managing role-based masking policies."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from backend.app.api.v1.auth import require_roles
from backend.app.core.config import get_settings
from backend.app.db.metadata_engine import get_metadata_db
from backend.app.db.metadata_models import ColumnClassification, MaskingPolicy, Role, User
from backend.app.db.repositories.discovery_repo import get_latest_completed_scan_run
from backend.app.db.repositories.policies_repo import list_policies, upsert_policy
from backend.app.db.repositories.sources_repo import get_source_by_id
from backend.app.db.target_engine import create_readonly_target_engine, resolve_source_url
from backend.app.schemas.policies import (
    PolicyRead,
    PolicySimulateRequest,
    PolicySimulateResponse,
    PolicyUpsertRequest,
    PolicyVerifyCheck,
    PolicyVerifyResponse,
)
from backend.app.services.audit_service import AuditWriteError, record_audit_event
from backend.app.services.masking_engine import mask_value
from backend.app.services.policy_engine import evaluate_column_policy, rules_from_orm
from backend.app.services.policy_verifier import verify_candidate_policy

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

    try:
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
            commit=False,
        )
        record_audit_event(
            db,
            actor=admin_user.username,
            roles=[r.role_name for r in admin_user.roles],
            source_name="metadata",
            query_or_action=f"POLICY_UPSERT:{role.role_name}:{payload.target_type}:{payload.target_value}",
            tables_columns={"policy_target": [payload.target_value]},
            decision="ADMIN_POLICY_CHANGE",
            masking_actions={"action": payload.action, "method": payload.method},
            commit=False,
        )
        db.commit()
        db.refresh(policy)
    except AuditWriteError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Failed to commit policy change and audit log.",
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


@router.post("/simulate", response_model=PolicySimulateResponse)
def simulate_policies(
    payload: PolicySimulateRequest,
    db: Session = Depends(get_metadata_db),
    admin_user: User = Depends(require_roles("admin")),
) -> PolicySimulateResponse:
    """Preview how active policies mask one sample row across multiple roles (Admin only)."""
    source = get_source_by_id(db, payload.source_id)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source not found.",
        )

    settings = get_settings()
    target_url = resolve_source_url(source.secret_reference)
    engine = create_readonly_target_engine(target_url)

    try:
        inspector = inspect(engine)
        table_map = {t.lower(): t for t in inspector.get_table_names()}
        req_table = payload.table_name.strip().lower()
        if req_table not in table_map:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Table '{payload.table_name}' not found in target source.",
            )
        actual_table = table_map[req_table]
        cols = [c["name"] for c in inspector.get_columns(actual_table)]
        quoted_table = (
            f"`{actual_table}`" if source.dialect == "mysql" else f'"{actual_table}"'
        )
        with engine.connect() as conn:
            row = conn.execute(text(f"SELECT * FROM {quoted_table} LIMIT 1")).mappings().first()
    finally:
        engine.dispose()

    if row is None:
        return PolicySimulateResponse(
            source_id=source.id,
            table_name=actual_table,
            comparisons=[],
        )

    latest_scan = get_latest_completed_scan_run(db, source.id)
    class_rows = (
        db.query(ColumnClassification)
        .filter(
            ColumnClassification.source_id == source.id,
            ColumnClassification.scan_run_id == latest_scan.id,
            ColumnClassification.table_name == actual_table,
        )
        .all()
        if latest_scan is not None
        else []
    )
    tag_map = {
        c.column_name.lower(): (
            c.approved_tag
            if c.review_status in {"APPROVED", "OVERRIDDEN"} and c.approved_tag
            else None
        )
        for c in class_rows
    }
    orm_policies = db.query(MaskingPolicy).filter(MaskingPolicy.enabled.is_(True)).all()
    rules = rules_from_orm(orm_policies)

    comparisons: list[dict] = []
    for col in cols:
        approved_tag = tag_map.get(col.lower())
        entry: dict = {
            "column": col,
            "approved_tag": approved_tag or "UNREVIEWED (DENY)",
        }
        raw_val = row.get(col)
        for role_name in payload.roles:
            decision = evaluate_column_policy(
                role_names=[role_name],
                table_name=actual_table,
                column_name=col,
                approved_tag=approved_tag,
                policies=rules,
            )
            if decision.action == "DENY":
                masked = "DENIED"
            else:
                method = "ALLOW" if decision.action == "ALLOW" else (decision.method or "REDACT")
                masked = mask_value(
                    raw_val,
                    method=method,
                    params=decision.params,
                    hmac_secret=settings.hmac_secret_key,
                )
            entry[f"{role_name}_action"] = (
                decision.action if decision.action != "MASK" else decision.method
            )
            entry[f"{role_name}_output"] = masked
        comparisons.append(entry)

    try:
        record_audit_event(
            db,
            actor=admin_user.username,
            roles=[r.role_name for r in admin_user.roles],
            source_name=source.name,
            query_or_action=f"POLICY_SIMULATE:{actual_table}:{','.join(payload.roles)}",
            tables_columns={actual_table: cols},
            decision="ADMIN_POLICY_SIMULATION",
            masking_actions={"roles": payload.roles},
            row_count=1 if comparisons else 0,
        )
    except AuditWriteError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return PolicySimulateResponse(
        source_id=source.id,
        table_name=actual_table,
        comparisons=comparisons,
    )


@router.post("/verify", response_model=PolicyVerifyResponse)
def verify_policy_change(
    payload: PolicyUpsertRequest,
    db: Session = Depends(get_metadata_db),
    admin_user: User = Depends(require_roles("admin")),
) -> PolicyVerifyResponse:
    """Run deterministic security checks on a candidate policy before activation (Admin only)."""
    role = db.query(Role).filter(Role.role_name == payload.role_name).first()
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role '{payload.role_name}' not found.",
        )

    settings = get_settings()
    result = verify_candidate_policy(
        role_name=payload.role_name,
        target_type=payload.target_type,
        target_value=payload.target_value,
        action=payload.action,
        method=payload.method,
        params=payload.params,
        priority=payload.priority,
        enabled=payload.enabled,
        hmac_secret=settings.hmac_secret_key,
    )

    try:
        record_audit_event(
            db,
            actor=admin_user.username,
            roles=[r.role_name for r in admin_user.roles],
            source_name="metadata",
            query_or_action=(
                f"POLICY_VERIFY:{payload.role_name}:{payload.target_type}:{payload.target_value}"
            ),
            tables_columns={"policy_target": [payload.target_value]},
            decision="ADMIN_POLICY_VERIFICATION",
            masking_actions={
                "action": payload.action,
                "method": payload.method,
                "passed": result.passed,
            },
        )
    except AuditWriteError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return PolicyVerifyResponse(
        passed=result.passed,
        checks=[
            PolicyVerifyCheck(name=c.name, status=c.status, detail=c.detail)
            for c in result.checks
        ],
        preview=result.preview,
    )
