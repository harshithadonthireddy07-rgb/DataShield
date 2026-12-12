"""Pydantic schemas for target data source management."""

from pydantic import BaseModel, ConfigDict


class DataSourceRead(BaseModel):
    """Public metadata representation of a configured data source (no secrets)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    dialect: str
    enabled: bool


class DataSourceTestResult(BaseModel):
    """Response for testing read-only connectivity to a target source."""

    source_id: int
    ok: bool
    dialect: str
    table_count: int
    tables: list[str]
    error: str | None = None
