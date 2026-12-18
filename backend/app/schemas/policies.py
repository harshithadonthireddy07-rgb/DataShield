"""Pydantic schemas for role-based masking policy management."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

PolicyTargetType = Literal["TAG", "COLUMN"]
PolicyAction = Literal["ALLOW", "MASK", "DENY"]
MaskingMethod = Literal[
    "REDACT",
    "PARTIAL_MASK",
    "HMAC_PSEUDONYM",
    "NUMERIC_BUCKET",
    "NUMERIC_ROUND",
]


class PolicyUpsertRequest(BaseModel):
    """Request payload to create or update a masking policy."""

    role_name: str
    target_type: PolicyTargetType
    target_value: str
    action: PolicyAction
    method: MaskingMethod | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    priority: int = 100
    enabled: bool = True


class PolicyRead(BaseModel):
    """Masking policy representation returned by API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    role_id: int
    role_name: str
    target_type: str
    target_value: str
    action: str
    method: str | None
    params_json: str
    priority: int
    enabled: bool


class PolicySimulateRequest(BaseModel):
    """Request payload to simulate active policies across roles on one sample row."""

    source_id: int
    table_name: str
    roles: list[str] = Field(min_length=1)


class PolicySimulateResponse(BaseModel):
    """Side-by-side policy simulation response."""

    source_id: int
    table_name: str
    comparisons: list[dict[str, Any]]


class PolicyVerifyCheck(BaseModel):
    """Single deterministic check result for a candidate policy."""

    name: str
    status: Literal["PASS", "WARN", "FAIL"]
    detail: str


class PolicyVerifyResponse(BaseModel):
    """Verification checklist and synthetic preview for a candidate policy."""

    passed: bool
    checks: list[PolicyVerifyCheck]
    preview: dict[str, Any]
