"""API router for target data source listing and connectivity testing."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.v1.auth import require_roles
from backend.app.db.metadata_engine import get_metadata_db
from backend.app.db.metadata_models import User
from backend.app.db.repositories.discovery_repo import (
    complete_scan_run,
    create_scan_run,
    fail_scan_run,
)
from backend.app.db.repositories.sources_repo import get_source_by_id, list_sources
from backend.app.db.target_engine import resolve_source_url, test_target_connection
from backend.app.schemas.discovery import ScanRunSummary
from backend.app.schemas.sources import DataSourceRead, DataSourceTestResult
from backend.app.services.audit_service import AuditWriteError, record_audit_event
from backend.app.services.classifier import classify_column
from backend.app.services.schema_scanner import scan_target_schema

router = APIRouter(prefix="/api/v1/sources", tags=["sources"])


@router.get("", response_model=list[DataSourceRead])
def get_sources(
    db: Session = Depends(get_metadata_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[DataSourceRead]:
    """List all configured target data sources (secrets omitted)."""
    return [DataSourceRead.model_validate(src) for src in list_sources(db)]


@router.post("/{source_id}/test", response_model=DataSourceTestResult)
def test_source_connection(
    source_id: int,
    db: Session = Depends(get_metadata_db),
    _admin: User = Depends(require_roles("admin")),
) -> DataSourceTestResult:
    """Test read-only connectivity to the specified target data source."""
    source = get_source_by_id(db, source_id)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source not found.",
        )

    try:
        url = resolve_source_url(source.secret_reference)
    except ValueError as exc:
        return DataSourceTestResult(
            source_id=source.id,
            ok=False,
            dialect=source.dialect,
            table_count=0,
            tables=[],
            error=str(exc),
        )

    result = test_target_connection(url)
    return DataSourceTestResult(
        source_id=source.id,
        ok=result.ok,
        dialect=result.dialect,
        table_count=result.table_count,
        tables=result.tables,
        error=result.error,
    )


@router.post("/{source_id}/scan", response_model=ScanRunSummary)
def scan_source(
    source_id: int,
    db: Session = Depends(get_metadata_db),
    admin_user: User = Depends(require_roles("admin")),
) -> ScanRunSummary:
    """Run bounded schema discovery and deterministic classification on a target source."""
    source = get_source_by_id(db, source_id)
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source not found.",
        )

    try:
        url = resolve_source_url(source.secret_reference)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    scan_run = create_scan_run(db, source.id)
    try:
        scan_output = scan_target_schema(url)
        classifications = [classify_column(col) for col in scan_output.columns]
        needs_review_count = sum(1 for item in classifications if item.needs_review)

        tables_cols: dict[str, list[str]] = {}
        for col in scan_output.columns:
            tables_cols.setdefault(col.table_name, []).append(col.column_name)

        completed = complete_scan_run(
            db=db,
            scan=scan_run,
            schema_fingerprint=scan_output.schema_fingerprint,
            classifications=classifications,
            commit=False,
        )
        record_audit_event(
            db,
            actor=admin_user.username,
            roles=[r.role_name for r in admin_user.roles],
            source_name=source.name,
            query_or_action=f"DISCOVERY_SCAN:{source.name}",
            tables_columns=tables_cols,
            decision="ADMIN_DISCOVERY_SCAN",
            masking_actions={
                "scan_id": scan_run.id,
                "tables_scanned": scan_output.table_count,
                "columns_classified": len(classifications),
                "needs_review": needs_review_count,
            },
            row_count=len(classifications),
            commit=False,
        )
        db.commit()
        db.refresh(completed)
    except AuditWriteError as exc:
        db.rollback()
        fail_scan_run(db, scan_run.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        db.rollback()
        fail_scan_run(db, scan_run.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Failed to complete discovery scan and audit log.",
        ) from exc

    return ScanRunSummary(
        scan_id=completed.id,
        source_id=source.id,
        status=completed.status,
        schema_fingerprint=completed.schema_fingerprint,
        tables_scanned=scan_output.table_count,
        columns_classified=len(classifications),
        needs_review_count=needs_review_count,
    )
