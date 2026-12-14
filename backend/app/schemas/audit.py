"""Pydantic schemas for audit trail inspection."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuditEventRead(BaseModel):
    """Read-only audit event representation (never contains raw PII or secrets)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    timestamp: datetime
    actor: str
    roles_snapshot: str
    source_name: str
    query_fingerprint: str
    tables_columns_json: str
    decision: str
    masking_actions_json: str
    row_count: int
    duration_ms: int
