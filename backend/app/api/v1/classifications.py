"""API router for reviewing and overriding column sensitivity classifications."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.v1.auth import require_roles
from backend.app.db.metadata_engine import get_metadata_db
from backend.app.db.metadata_models import User
from backend.app.db.repositories.discovery_repo import (
    get_classification_by_id,
    update_classification_review,
)
from backend.app.schemas.discovery import ClassificationReviewUpdate, ColumnClassificationRead
from backend.app.services.audit_service import AuditWriteError, record_audit_event

router = APIRouter(prefix="/api/v1/classifications", tags=["classifications"])


@router.patch("/{classification_id}", response_model=ColumnClassificationRead)
def review_classification(
    classification_id: int,
    payload: ClassificationReviewUpdate,
    db: Session = Depends(get_metadata_db),
    admin_user: User = Depends(require_roles("admin")),
) -> ColumnClassificationRead:
    """Approve or override a proposed column classification tag."""
    # TODO(TASK-019): emit audit event on classification override/approval
    record = get_classification_by_id(db, classification_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Classification record not found.",
        )

    try:
        updated = update_classification_review(
            db=db,
            record=record,
            approved_tag=payload.approved_tag,
            review_status=payload.review_status,
            reviewed_by=admin_user.username,
            commit=False,
        )
        record_audit_event(
            db,
            actor=admin_user.username,
            roles=[r.role_name for r in admin_user.roles],
            source_name=f"source:{record.source_id}",
            query_or_action=f"CLASSIFICATION_REVIEW:{record.table_name}.{record.column_name}",
            tables_columns={record.table_name: [record.column_name]},
            decision="ADMIN_CLASSIFICATION_CHANGE",
            masking_actions={
                "approved_tag": payload.approved_tag,
                "review_status": payload.review_status,
            },
            commit=False,
        )
        db.commit()
        db.refresh(updated)
    except AuditWriteError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Failed to commit classification change and audit log.",
        ) from exc
    return ColumnClassificationRead.model_validate(updated)
