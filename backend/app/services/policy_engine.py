"""Deterministic policy evaluation engine with column > tag precedence and multi-role deny-wins."""

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PolicyRule:
    """In-memory representation of an active masking policy."""

    role_name: str
    target_type: str  # TAG | COLUMN
    target_value: str
    action: str  # ALLOW | MASK | DENY
    method: str | None = None
    params: dict[str, Any] = field(default_factory=dict)
    priority: int = 100
    enabled: bool = True


@dataclass(frozen=True)
class PolicyDecision:
    """Effective policy decision for a single (user_roles, table, column)."""

    action: str  # ALLOW | MASK | DENY
    method: str | None
    params: dict[str, Any]
    rationale: str

    @property
    def blocks_inference_clauses(self) -> bool:
        """Return True if column cannot be used in WHERE, ORDER BY, GROUP BY, or JOIN ON."""
        return self.action == "DENY" or (self.action == "MASK" and self.method == "REDACT")


def _restrictiveness_rank(action: str, method: str | None) -> int:
    """Rank restrictiveness for equal-specificity and multi-role deny-wins resolution."""
    if action == "DENY":
        return 4
    if action == "MASK" and method == "REDACT":
        return 3
    if action == "MASK":
        return 2
    if action == "ALLOW":
        return 1
    return 4


def _pick_most_restrictive(candidates: list[PolicyRule], rationale_prefix: str) -> PolicyDecision:
    """Select the most restrictive rule from a non-empty list of equal-specificity rules."""
    best = max(
        candidates,
        key=lambda r: (_restrictiveness_rank(r.action, r.method), -r.priority),
    )
    return PolicyDecision(
        action=best.action,
        method=best.method,
        params=dict(best.params),
        rationale=f"{rationale_prefix}:{best.role_name}:{best.target_type}:{best.target_value}",
    )


def _evaluate_single_role(
    role_name: str,
    fq_column: str,
    approved_tag: str,
    policies: list[PolicyRule],
) -> PolicyDecision:
    """Evaluate effective decision for one role: COLUMN overrides TAG; missing -> DENY."""
    active = [p for p in policies if p.enabled and p.role_name == role_name]

    col_matches = [
        p for p in active if p.target_type == "COLUMN" and p.target_value.lower() == fq_column
    ]
    if col_matches:
        return _pick_most_restrictive(col_matches, "column_policy")

    tag_matches = [
        p
        for p in active
        if p.target_type == "TAG" and p.target_value.upper() == approved_tag.upper()
    ]
    if tag_matches:
        return _pick_most_restrictive(tag_matches, "tag_policy")

    return PolicyDecision(
        action="DENY",
        method=None,
        params={},
        rationale=f"default_deny_no_policy:{role_name}",
    )


def evaluate_column_policy(
    role_names: list[str],
    table_name: str,
    column_name: str,
    approved_tag: str | None,
    policies: list[PolicyRule],
) -> PolicyDecision:
    """Resolve effective policy for a column across all assigned roles (deny-wins)."""
    if not approved_tag:
        return PolicyDecision(
            action="DENY",
            method=None,
            params={},
            rationale="default_deny_unreviewed_column",
        )

    if not role_names:
        return PolicyDecision(
            action="DENY",
            method=None,
            params={},
            rationale="default_deny_no_roles",
        )

    fq_column = f"{table_name}.{column_name}".lower()
    per_role_decisions = [
        _evaluate_single_role(role, fq_column, approved_tag, policies)
        for role in role_names
    ]
    return max(
        per_role_decisions,
        key=lambda d: _restrictiveness_rank(d.action, d.method),
    )


def rules_from_orm(orm_policies: list[Any]) -> list[PolicyRule]:
    """Convert MaskingPolicy ORM objects into PolicyRule dataclasses."""
    rules: list[PolicyRule] = []
    for p in orm_policies:
        try:
            params = json.loads(p.params_json) if p.params_json else {}
        except json.JSONDecodeError:
            params = {}
        rules.append(
            PolicyRule(
                role_name=p.role.role_name,
                target_type=p.target_type,
                target_value=p.target_value,
                action=p.action,
                method=p.method,
                params=params,
                priority=p.priority,
                enabled=p.enabled,
            )
        )
    return rules
