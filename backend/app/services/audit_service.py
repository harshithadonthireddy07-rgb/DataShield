"""Fail-closed audit logging service (never stores raw PII, SQL literals, or secrets)."""

import hashlib
import json
from typing import Any

from sqlalchemy.orm import Session

from backend.app.db.metadata_models import AuditEvent


class AuditWriteError(RuntimeError):
    """Raised when writing a required audit event fails (triggers fail-closed abort)."""


def fingerprint_query(sql_or_action: str) -> str:
    """Return a deterministic SHA-256 fingerprint of a query or admin action."""
    return hashlib.sha256(sql_or_action.strip().encode("utf-8")).hexdigest()


def record_audit_event(
    db: Session,
    *,
    actor: str,
    roles: list[str],
    source_name: str,
    query_or_action: str,
    tables_columns: dict[str, Any],
    decision: str,
    masking_actions: dict[str, Any],
    row_count: int = 0,
    duration_ms: int = 0,
    commit: bool = True,
) -> AuditEvent:
    """Persist an audit event; raises AuditWriteError on failure so callers fail closed."""
    try:
        event = AuditEvent(
            actor=actor,
            roles_snapshot=",".join(sorted(roles)),
            source_name=source_name,
            query_fingerprint=fingerprint_query(query_or_action),
            tables_columns_json=json.dumps(tables_columns, sort_keys=True),
            decision=decision,
            masking_actions_json=json.dumps(masking_actions, sort_keys=True),
            row_count=row_count,
            duration_ms=duration_ms,
        )
        db.add(event)
        if commit:
            db.commit()
            db.refresh(event)
        else:
            db.flush()
        return event
    except Exception as exc:
        db.rollback()
        raise AuditWriteError("Required audit log write failed; aborting operation.") from exc


def list_audit_events(
    db: Session,
    *,
    actor: str | None = None,
    decision: str | None = None,
    source_name: str | None = None,
    limit: int = 100,
) -> list[AuditEvent]:
    """Query audit events with optional metadata filters (newest first)."""
    query = db.query(AuditEvent)
    if actor:
        query = query.filter(AuditEvent.actor == actor)
    if decision:
        query = query.filter(AuditEvent.decision == decision)
    if source_name:
        query = query.filter(AuditEvent.source_name == source_name)
    safe_limit = max(1, min(limit, 500))
    return list(query.order_by(AuditEvent.id.desc()).limit(safe_limit).all())
