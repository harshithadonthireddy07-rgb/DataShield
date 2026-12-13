"""Unit tests for deterministic policy evaluation, precedence, and multi-role deny-wins."""

from backend.app.services.policy_engine import PolicyRule, evaluate_column_policy


def test_unreviewed_or_missing_tag_defaults_to_deny() -> None:
    """Unclassified/unreviewed columns must default to DENY."""
    rules = [
        PolicyRule(role_name="support", target_type="TAG", target_value="PUBLIC", action="ALLOW")
    ]
    decision = evaluate_column_policy(["support"], "customers", "col_7", None, rules)
    assert decision.action == "DENY"
    assert decision.blocks_inference_clauses is True


def test_column_policy_overrides_tag_policy() -> None:
    """Column-specific rule overrides tag-wide rule for the same role."""
    rules = [
        PolicyRule(role_name="support", target_type="TAG", target_value="PII_HIGH", action="DENY"),
        PolicyRule(
            role_name="support",
            target_type="COLUMN",
            target_value="customers.mob_no",
            action="MASK",
            method="PARTIAL_MASK",
            params={"type": "phone"},
        ),
    ]
    decision = evaluate_column_policy(["support"], "customers", "mob_no", "PII_HIGH", rules)
    assert decision.action == "MASK"
    assert decision.method == "PARTIAL_MASK"
    assert decision.blocks_inference_clauses is False


def test_multi_role_deny_wins() -> None:
    """When user holds multiple roles, the most restrictive decision wins."""
    rules = [
        PolicyRule(role_name="support", target_type="TAG", target_value="PII_HIGH", action="ALLOW"),
        PolicyRule(
            role_name="analyst",
            target_type="TAG",
            target_value="PII_HIGH",
            action="MASK",
            method="REDACT",
        ),
    ]
    decision = evaluate_column_policy(
        ["support", "analyst"], "customers", "cust_nm", "PII_HIGH", rules
    )
    assert decision.action == "MASK"
    assert decision.method == "REDACT"
    assert decision.blocks_inference_clauses is True

    rules.append(
        PolicyRule(role_name="auditor", target_type="TAG", target_value="PII_HIGH", action="DENY")
    )
    decision_with_auditor = evaluate_column_policy(
        ["support", "analyst", "auditor"], "customers", "cust_nm", "PII_HIGH", rules
    )
    assert decision_with_auditor.action == "DENY"


def test_missing_policy_defaults_to_deny() -> None:
    """If no policy matches the role and tag/column, default to DENY."""
    decision = evaluate_column_policy(["analyst"], "customers", "cust_nm", "PII_HIGH", [])
    assert decision.action == "DENY"
