"""Pydantic schemas for schema discovery scans and column classifications."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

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


class ScanRunListItem(BaseModel):
    """Lightweight scan run summary for historical scan selection."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    started_at: datetime
    completed_at: datetime | None
    status: str
    schema_fingerprint: str
    classification_count: int
    pending_count: int
    approved_count: int
    overridden_count: int


class ScanComparisonColumnEntry(BaseModel):
    """Column entry added or removed between two scans."""

    table_name: str
    column_name: str
    proposed_tag: str
    approved_tag: str | None
    confidence: float
    review_status: str


class ScanComparisonColumnChange(BaseModel):
    """Column whose classification, confidence, or review status changed between scans."""

    table_name: str
    column_name: str
    base_proposed_tag: str
    target_proposed_tag: str
    base_approved_tag: str | None
    target_approved_tag: str | None
    base_confidence: float
    target_confidence: float
    base_review_status: str
    target_review_status: str


class ScanComparisonResponse(BaseModel):
    """Diff between two historical discovery scans."""

    base_scan_id: int
    target_scan_id: int
    source_id: int
    added_columns: list[ScanComparisonColumnEntry]
    removed_columns: list[ScanComparisonColumnEntry]
    changed_columns: list[ScanComparisonColumnChange]


class BulkApproveRequest(BaseModel):
    """Payload to bulk-approve high-confidence pending columns in a scan."""

    min_confidence: float = Field(default=0.80, ge=0.0, le=1.0)


class BulkApproveResponse(BaseModel):
    """Summary returned after bulk-approving a scan's pending columns."""

    scan_id: int
    approved_count: int
