"""API router for retrieving schema discovery scan results."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.api.v1.auth import require_roles
from backend.app.db.metadata_engine import get_metadata_db
from backend.app.db.metadata_models import User
from backend.app.db.repositories.discovery_repo import (
    compare_scan_runs,
    get_scan_run,
    list_scan_runs,
)
from backend.app.schemas.discovery import (
    ScanComparisonResponse,
    ScanRunDetail,
    ScanRunListItem,
)

router = APIRouter(prefix="/api/v1/scans", tags=["discovery"])


@router.get("", response_model=list[ScanRunListItem])
def list_scans(
    source_id: int | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_metadata_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[ScanRunListItem]:
    """List historical discovery scan runs ordered newest-first."""
    scans = list_scan_runs(db, source_id=source_id, status_filter=status_filter, limit=limit)
    results: list[ScanRunListItem] = []
    for scan in scans:
        items = scan.classifications
        results.append(
            ScanRunListItem(
                id=scan.id,
                source_id=scan.source_id,
                started_at=scan.started_at,
                completed_at=scan.completed_at,
                status=scan.status,
                schema_fingerprint=scan.schema_fingerprint,
                classification_count=len(items),
                pending_count=sum(1 for c in items if c.review_status == "PENDING"),
                approved_count=sum(1 for c in items if c.review_status == "APPROVED"),
                overridden_count=sum(1 for c in items if c.review_status == "OVERRIDDEN"),
            )
        )
    return results


@router.get("/{scan_id}", response_model=ScanRunDetail)
def read_scan_run(
    scan_id: int,
    db: Session = Depends(get_metadata_db),
    _admin: User = Depends(require_roles("admin")),
) -> ScanRunDetail:
    """Retrieve a discovery scan run and its proposed/reviewed classifications."""
    scan = get_scan_run(db, scan_id)
    if scan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan run not found.")
    return ScanRunDetail.model_validate(scan)


@router.get("/{base_scan_id}/compare/{target_scan_id}", response_model=ScanComparisonResponse)
def compare_scans(
    base_scan_id: int,
    target_scan_id: int,
    db: Session = Depends(get_metadata_db),
    _admin: User = Depends(require_roles("admin")),
) -> ScanComparisonResponse:
    """Compare two historical scans for added, removed, or changed columns."""
    base_scan = get_scan_run(db, base_scan_id)
    target_scan = get_scan_run(db, target_scan_id)
    if base_scan is None or target_scan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan run not found.")
    if base_scan.source_id != target_scan.source_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Scans must belong to the same data source to be compared.",
        )
    diff = compare_scan_runs(db, base_scan, target_scan)
    return ScanComparisonResponse.model_validate(diff)
