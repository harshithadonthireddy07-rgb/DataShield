"""API router for retrieving schema discovery scan results."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.db.metadata_engine import get_metadata_db
from backend.app.db.repositories.discovery_repo import get_scan_run
from backend.app.schemas.discovery import ScanRunDetail

router = APIRouter(prefix="/api/v1/scans", tags=["discovery"])


@router.get("/{scan_id}", response_model=ScanRunDetail)
def read_scan_run(scan_id: int, db: Session = Depends(get_metadata_db)) -> ScanRunDetail:
    """Retrieve a discovery scan run and its proposed/reviewed classifications."""
    # TODO(TASK-011): enforce admin role dependency
    scan = get_scan_run(db, scan_id)
    if scan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan run not found.")
    return ScanRunDetail.model_validate(scan)
