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
    """Insert independent classification results for this scan and mark it COMPLETED."""
    for item in classifications:
        db.add(
            ColumnClassification(
                source_id=scan.source_id,
                scan_run_id=scan.id,
                table_name=item.table_name,
                column_name=item.column_name,
                proposed_tag=item.proposed_tag,
                approved_tag=None,
                confidence=item.confidence,
                evidence=item.evidence,
                review_status="PENDING",
                reviewed_by=None,
            )
        )

    scan.status = "COMPLETED"
    scan.schema_fingerprint = schema_fingerprint
    scan.completed_at = datetime.now(timezone.utc)
    if commit:
        db.commit()
        db.refresh(scan)
    else:
        db.flush()
    return scan


def fail_scan_run(db: Session, scan_id: int, commit: bool = True) -> ScanRun | None:
    """Mark a scan run as FAILED without attaching partial classification rows."""
    scan = db.query(ScanRun).filter(ScanRun.id == scan_id).first()
    if scan is None:
        return None
    scan.status = "FAILED"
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


def list_scan_runs(
    db: Session,
    source_id: int | None = None,
    status_filter: str | None = None,
    limit: int = 50,
) -> list[ScanRun]:
    """List scan runs ordered newest-first, optionally filtered by source or status."""
    query = db.query(ScanRun)
    if source_id is not None:
        query = query.filter(ScanRun.source_id == source_id)
    if status_filter is not None:
        query = query.filter(ScanRun.status == status_filter)
    return list(query.order_by(ScanRun.id.desc()).limit(limit).all())


def get_latest_completed_scan_run(db: Session, source_id: int) -> ScanRun | None:
    """Return the most recent COMPLETED scan run for a data source."""
    return (
        db.query(ScanRun)
        .filter(ScanRun.source_id == source_id, ScanRun.status == "COMPLETED")
        .order_by(ScanRun.id.desc())
        .first()
    )


def compare_scan_runs(db: Session, base_scan: ScanRun, target_scan: ScanRun) -> dict:
    """Compare two scans and return added, removed, and changed column classifications."""
    base_map = {
        (c.table_name, c.column_name): c
        for c in base_scan.classifications
    }
    target_map = {
        (c.table_name, c.column_name): c
        for c in target_scan.classifications
    }

    added: list[dict] = []
    removed: list[dict] = []
    changed: list[dict] = []

    for key in sorted(target_map.keys() - base_map.keys()):
        col = target_map[key]
        added.append(
            {
                "table_name": col.table_name,
                "column_name": col.column_name,
                "proposed_tag": col.proposed_tag,
                "approved_tag": col.approved_tag,
                "confidence": col.confidence,
                "review_status": col.review_status,
            }
        )

    for key in sorted(base_map.keys() - target_map.keys()):
        col = base_map[key]
        removed.append(
            {
                "table_name": col.table_name,
                "column_name": col.column_name,
                "proposed_tag": col.proposed_tag,
                "approved_tag": col.approved_tag,
                "confidence": col.confidence,
                "review_status": col.review_status,
            }
        )

    for key in sorted(base_map.keys() & target_map.keys()):
        b = base_map[key]
        t = target_map[key]
        if (
            b.proposed_tag != t.proposed_tag
            or b.approved_tag != t.approved_tag
            or abs(b.confidence - t.confidence) > 1e-6
            or b.review_status != t.review_status
        ):
            changed.append(
                {
                    "table_name": t.table_name,
                    "column_name": t.column_name,
                    "base_proposed_tag": b.proposed_tag,
                    "target_proposed_tag": t.proposed_tag,
                    "base_approved_tag": b.approved_tag,
                    "target_approved_tag": t.approved_tag,
                    "base_confidence": b.confidence,
                    "target_confidence": t.confidence,
                    "base_review_status": b.review_status,
                    "target_review_status": t.review_status,
                }
            )

    return {
        "base_scan_id": base_scan.id,
        "target_scan_id": target_scan.id,
        "source_id": target_scan.source_id,
        "added_columns": added,
        "removed_columns": removed,
        "changed_columns": changed,
    }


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


def bulk_approve_scan_classifications(
    db: Session,
    scan_id: int,
    min_confidence: float,
    reviewed_by: str,
    commit: bool = True,
) -> list[ColumnClassification]:
    """Approve all PENDING columns in a scan meeting the confidence threshold."""
    records = list(
        db.query(ColumnClassification)
        .filter(
            ColumnClassification.scan_run_id == scan_id,
            ColumnClassification.review_status == "PENDING",
            ColumnClassification.confidence >= min_confidence,
        )
        .all()
    )
    for rec in records:
        rec.approved_tag = rec.proposed_tag
        rec.review_status = "APPROVED"
        rec.reviewed_by = reviewed_by
    if commit:
        db.commit()
    else:
        db.flush()
    return records
