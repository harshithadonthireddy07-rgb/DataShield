"""API router for reviewing and overriding column sensitivity classifications."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.db.metadata_engine import get_metadata_db
from backend.app.db.repositories.discovery_repo import (
    get_classification_by_id,
    update_classification_review,
)
from backend.app.schemas.discovery import ClassificationReviewUpdate, ColumnClassificationRead

router = APIRouter(prefix="/api/v1/classifications", tags=["classifications"])


@router.patch("/{classification_id}", response_model=ColumnClassificationRead)
def review_classification(
    classification_id: int,
    payload: ClassificationReviewUpdate,
    db: Session = Depends(get_metadata_db),
) -> ColumnClassificationRead:
    """Approve or override a proposed column classification tag."""
    # TODO(TASK-011): enforce admin role dependency & audit change
    record = get_classification_by_id(db, classification_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Classification record not found.",
        )

    updated = update_classification_review(
        db=db,
        record=record,
        approved_tag=payload.approved_tag,
        review_status=payload.review_status,
        reviewed_by=payload.reviewed_by,
    )
    return ColumnClassificationRead.model_validate(updated)
