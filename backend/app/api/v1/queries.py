"""API router for pre-approved templates and secure masked query execution."""

import os

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.v1.auth import require_roles
from backend.app.core.config import get_settings
from backend.app.db.metadata_engine import get_metadata_db
from backend.app.db.metadata_models import DataSource, User
from backend.app.db.repositories.sources_repo import get_source_by_id
from backend.app.schemas.queries import (
    QueryExecuteRequest,
    QueryExecuteResponse,
    QueryTemplateRead,
)
from backend.app.services.audit_service import AuditWriteError
from backend.app.services.column_lineage import QueryPolicyDeniedError
from backend.app.services.query_executor import execute_gateway_query, list_query_templates
from backend.app.services.sql_validator import SQLValidationError

router = APIRouter(prefix="/api/v1/queries", tags=["queries"])


def _resolve_default_source(db: Session) -> DataSource | None:
    """Select the default enabled data source, preferring PostgreSQL when configured."""
    enabled_sources = (
        db.query(DataSource)
        .filter(DataSource.enabled.is_(True))
        .order_by(DataSource.id.asc())
        .all()
    )
    if not enabled_sources:
        return None

    settings = get_settings()
    postgres_configured = bool(
        os.getenv("POSTGRES_TARGET_DATABASE_URL") or settings.postgres_target_database_url
    )
    if postgres_configured:
        for src in enabled_sources:
            if src.name == "saffron_bank_postgres":
                return src

    for src in enabled_sources:
        if src.name == "saffron_bank_sqlite":
            return src
    return enabled_sources[0]


@router.get("/templates", response_model=list[QueryTemplateRead])
def get_templates(
    _user: User = Depends(require_roles("support", "analyst", "admin")),
) -> list[QueryTemplateRead]:
    """List pre-approved query templates for the Employee Query Workbench."""
    return list_query_templates()


@router.post("/execute", response_model=QueryExecuteResponse)
def execute_query(
    payload: QueryExecuteRequest,
    db: Session = Depends(get_metadata_db),
    current_user: User = Depends(require_roles("support", "analyst", "admin")),
) -> QueryExecuteResponse:
    """Validate, authorize, execute read-only, mask in-memory, and audit a query."""
    if payload.sql is not None and not get_settings().allow_raw_sql:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Direct raw SQL is disabled; use a pre-approved template or "
                "the constrained query builder."
            ),
        )

    if payload.source_id is not None:
        source = get_source_by_id(db, payload.source_id)
    else:
        source = _resolve_default_source(db)

    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target data source not found.",
        )

    try:
        result = execute_gateway_query(
            db,
            user=current_user,
            source=source,
            template_id=payload.template_id,
            builder=payload.builder,
            raw_sql=payload.sql,
            params=payload.params,
        )
        return QueryExecuteResponse(**result)
    except SQLValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except QueryPolicyDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except AuditWriteError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
