"""Unit tests for deterministic in-memory policy verification."""

from backend.app.services.policy_verifier import verify_candidate_policy


def test_verify_valid_mask_policy_passes() -> None:
    """Valid PARTIAL_MASK policy passes all checks and returns synthetic preview."""
    result = verify_candidate_policy(
        role_name="support",
        target_type="TAG",
        target_value="PII_HIGH",
        action="MASK",
        method="PARTIAL_MASK",
        params={"type": "phone"},
    )
    assert result.passed is True
    assert all(c.status == "PASS" for c in result.checks)
    assert result.preview["masked_output"] == "98XXXXXX10"


def test_verify_blocks_auditor_allow() -> None:
    """Auditor ALLOW fails the Auditor Isolation check."""
    result = verify_candidate_policy(
        role_name="auditor",
        target_type="TAG",
        target_value="PUBLIC",
        action="ALLOW",
        method=None,
        params={},
    )
    assert result.passed is False
    assert any(c.name == "Auditor Isolation" and c.status == "FAIL" for c in result.checks)


def test_verify_blocks_invalid_mask_params() -> None:
    """Invalid NUMERIC_BUCKET step fails the Masking Transform check."""
    result = verify_candidate_policy(
        role_name="analyst",
        target_type="TAG",
        target_value="FINANCIAL_CONFIDENTIAL",
        action="MASK",
        method="NUMERIC_BUCKET",
        params={"step": -100},
    )
    assert result.passed is False
    assert any(c.name == "Masking Transform" and c.status == "FAIL" for c in result.checks)


def test_verify_warns_on_non_admin_allow_sensitive_tag() -> None:
    """Non-admin ALLOW on PII_HIGH emits a WARN check while remaining non-blocking."""
    result = verify_candidate_policy(
        role_name="support",
        target_type="TAG",
        target_value="PII_HIGH",
        action="ALLOW",
        method=None,
        params={},
    )
    assert result.passed is True
    assert any(c.name == "Sensitive Tag Exposure" and c.status == "WARN" for c in result.checks)
