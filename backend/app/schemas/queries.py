"""Pydantic schemas for query templates, constrained builder, and gateway execution."""

from typing import Any

from pydantic import BaseModel, Field


class QueryTemplateRead(BaseModel):
    """Metadata for a pre-approved employee query template."""

    id: str
    name: str
    description: str
    default_params: dict[str, Any] = Field(default_factory=dict)


class ConstrainedBuilderSpec(BaseModel):
    """Constrained query builder payload (no raw SQL strings)."""

    table: str
    columns: list[str] = Field(min_length=1)
    limit: int = Field(default=25, ge=1, le=500)


class QueryExecuteRequest(BaseModel):
    """Request payload for executing a template, constrained builder, or SQL query."""

    source_id: int | None = None
    template_id: str | None = None
    builder: ConstrainedBuilderSpec | None = None
    sql: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)


class QueryExecuteResponse(BaseModel):
    """Masked query execution response returned to the client."""

    columns: list[str]
    rows: list[dict[str, Any]]
    masking_applied: dict[str, str]
    audit_id: int
    row_count: int
    duration_ms: int
