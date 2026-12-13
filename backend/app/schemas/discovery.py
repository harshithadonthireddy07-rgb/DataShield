"""Pydantic schemas for schema discovery scans and column classifications."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

ValidTag = Literal["PII_HIGH", "FINANCIAL_CONFIDENTIAL", "PUBLIC"]
ValidReviewStatus = Literal["PENDING", "APPROVED", "OVERRIDDEN"]


class ColumnClassificationRead(BaseModel):
    """Representation of a discovered column classification."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    scan_run_id: int | None
    table_name: str
    column_name: str
    proposed_tag: str
    approved_tag: str | None
    confidence: float
    evidence: str
    review_status: str
    reviewed_by: str | None


class ScanRunSummary(BaseModel):
    """Summary returned when a discovery scan completes."""

    scan_id: int
    source_id: int
    status: str
    schema_fingerprint: str
    tables_scanned: int
    columns_classified: int
    needs_review_count: int


class ScanRunDetail(BaseModel):
    """Detailed scan run including all column classifications."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    started_at: datetime
    completed_at: datetime | None
    status: str
    schema_fingerprint: str
    classifications: list[ColumnClassificationRead]


class ClassificationReviewUpdate(BaseModel):
    """Admin review/override payload for a column classification."""

    approved_tag: ValidTag
    review_status: ValidReviewStatus = "APPROVED"
    reviewed_by: str = "admin"
