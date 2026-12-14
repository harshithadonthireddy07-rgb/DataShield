"""API router for searching and filtering audit events (Admin and Auditor only)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.api.v1.auth import require_roles
from backend.app.db.metadata_engine import get_metadata_db
from backend.app.db.metadata_models import User
from backend.app.schemas.audit import AuditEventRead
from backend.app.services.audit_service import list_audit_events

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


@router.get("", response_model=list[AuditEventRead])
def read_audit_events(
    actor: str | None = Query(default=None),
    decision: str | None = Query(default=None),
    source_name: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_metadata_db),
    _user: User = Depends(require_roles("admin", "auditor")),
) -> list[AuditEventRead]:
    """Search audit events without exposing raw PII (Admin or Auditor only)."""
    events = list_audit_events(
        db,
        actor=actor,
        decision=decision,
        source_name=source_name,
        limit=limit,
    )
    return [AuditEventRead.model_validate(ev) for ev in events]
