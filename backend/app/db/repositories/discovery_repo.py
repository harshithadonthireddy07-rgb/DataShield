"""Repository helpers for scan runs and column classifications."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.app.db.metadata_models import ColumnClassification, ScanRun
from backend.app.services.classifier import ClassificationResult


def create_scan_run(db: Session, source_id: int) -> ScanRun:
    """Create a new RUNNING scan run record."""
    scan = ScanRun(source_id=source_id, status="RUNNING")
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan


def complete_scan_run(
    db: Session,
    scan: ScanRun,
    schema_fingerprint: str,
    classifications: list[ClassificationResult],
    commit: bool = True,
) -> ScanRun:
    """Persist classification results and mark the scan run COMPLETED."""
    for item in classifications:
        existing = (
            db.query(ColumnClassification)
            .filter(
                ColumnClassification.source_id == scan.source_id,
                ColumnClassification.table_name == item.table_name,
                ColumnClassification.column_name == item.column_name,
            )
            .first()
        )
        if existing is None:
            db.add(
                ColumnClassification(
                    source_id=scan.source_id,
                    scan_run_id=scan.id,
                    table_name=item.table_name,
                    column_name=item.column_name,
                    proposed_tag=item.proposed_tag,
                    confidence=item.confidence,
                    evidence=item.evidence,
                    review_status="PENDING",
                )
            )
        else:
            existing.scan_run_id = scan.id
            existing.proposed_tag = item.proposed_tag
            existing.confidence = item.confidence
            existing.evidence = item.evidence

    scan.status = "COMPLETED"
    scan.schema_fingerprint = schema_fingerprint
    scan.completed_at = datetime.now(timezone.utc)
    if commit:
        db.commit()
        db.refresh(scan)
    else:
        db.flush()
    return scan


def get_scan_run(db: Session, scan_id: int) -> ScanRun | None:
    """Fetch a scan run by ID."""
    return db.query(ScanRun).filter(ScanRun.id == scan_id).first()


def get_classification_by_id(db: Session, classification_id: int) -> ColumnClassification | None:
    """Fetch a column classification record by ID."""
    return (
        db.query(ColumnClassification)
        .filter(ColumnClassification.id == classification_id)
        .first()
    )


def update_classification_review(
    db: Session,
    record: ColumnClassification,
    approved_tag: str,
    review_status: str,
    reviewed_by: str,
    commit: bool = True,
) -> ColumnClassification:
    """Approve or override a column's sensitivity tag."""
    record.approved_tag = approved_tag
    record.review_status = review_status
    record.reviewed_by = reviewed_by
    if commit:
        db.commit()
        db.refresh(record)
    else:
        db.flush()
    return record
