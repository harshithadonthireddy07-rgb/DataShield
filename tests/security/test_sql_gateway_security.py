"""Security and unit tests for SQLGlot validator, column lineage, and inference guard."""

import pytest

from backend.app.services.column_lineage import (
    QueryPolicyDeniedError,
    enforce_query_policies,
    resolve_query_lineage,
)
from backend.app.services.policy_engine import PolicyRule
from backend.app.services.sql_validator import SQLValidationError, validate_sql

SCHEMA_MAP = {
    "customers": {"customer_id", "cust_nm", "mob_no", "city"},
    "accounts": {"account_no", "customer_id", "curr_bal"},
}

APPROVED_TAGS = {
    ("customers", "customer_id"): "PUBLIC",
    ("customers", "cust_nm"): "PII_HIGH",
    ("customers", "mob_no"): "PII_HIGH",
    ("customers", "city"): "PUBLIC",
    ("accounts", "account_no"): "FINANCIAL_CONFIDENTIAL",
    ("accounts", "customer_id"): "PUBLIC",
    ("accounts", "curr_bal"): "FINANCIAL_CONFIDENTIAL",
}

DEMO_POLICIES = [
    PolicyRule(role_name="support", target_type="TAG", target_value="PUBLIC", action="ALLOW"),
    PolicyRule(
        role_name="support",
        target_type="COLUMN",
        target_value="customers.mob_no",
        action="MASK",
        method="PARTIAL_MASK",
        params={"type": "phone"},
    ),
    PolicyRule(
        role_name="support",
        target_type="COLUMN",
        target_value="customers.cust_nm",
        action="MASK",
        method="REDACT",
    ),
    PolicyRule(
        role_name="support",
        target_type="COLUMN",
        target_value="accounts.curr_bal",
        action="DENY",
    ),
]


@pytest.mark.parametrize(
    "bad_sql",
    [
        "",
        "INSERT INTO customers (cust_nm) VALUES ('x')",
        "UPDATE customers SET cust_nm = 'x'",
        "DELETE FROM customers",
        "DROP TABLE customers",
        "SELECT cust_nm FROM customers; DROP TABLE customers",
        "SELECT * FROM customers",
        "SELECT c.* FROM customers c",
        "WITH cte AS (SELECT cust_nm FROM customers) SELECT cust_nm FROM cte",
        "SELECT cust_nm FROM (SELECT cust_nm FROM customers)",
        "SELECT cust_nm FROM customers UNION SELECT account_no FROM accounts",
        "SELECT c.cust_nm FROM customers c LEFT JOIN accounts a ON c.customer_id = a.customer_id",
    ],
)
def test_sql_validator_rejects_unsafe_constructs(bad_sql: str) -> None:
    """Writes, stacked queries, SELECT *, CTEs, subqueries, UNION, and LEFT JOIN are rejected."""
    with pytest.raises(SQLValidationError):
        validate_sql(bad_sql, dialect="sqlite")


def test_sql_validator_enforces_limit_and_dialects() -> None:
    """Validator injects default LIMIT and clamps excessive LIMIT on sqlite & postgres."""
    res_default = validate_sql("SELECT cust_nm FROM customers", dialect="sqlite", max_rows=200)
    assert "LIMIT 200" in res_default.normalized_sql

    res_clamped = validate_sql(
        "SELECT cust_nm FROM customers LIMIT 9999", dialect="postgres", max_rows=500
    )
    assert "LIMIT 500" in res_clamped.normalized_sql


def test_lineage_rejects_ambiguous_and_unknown_columns() -> None:
    """Ambiguous unqualified join columns and unknown columns are rejected."""
    ambiguous = validate_sql(
        "SELECT customer_id FROM customers c INNER JOIN accounts a ON c.customer_id = a.customer_id"
    )
    with pytest.raises(SQLValidationError, match="Ambiguous"):
        resolve_query_lineage(ambiguous.ast, SCHEMA_MAP)

    unknown = validate_sql("SELECT secret_col FROM customers")
    with pytest.raises(SQLValidationError, match="Unknown column"):
        resolve_query_lineage(unknown.ast, SCHEMA_MAP)


def test_alias_obfuscation_cannot_bypass_deny() -> None:
    """Aliasing a DENY column still resolves to the physical column and is denied."""
    parsed = validate_sql(
        "SELECT a.curr_bal AS safe_looking_col FROM accounts a"
    )
    lineage = resolve_query_lineage(parsed.ast, SCHEMA_MAP)
    with pytest.raises(QueryPolicyDeniedError, match="accounts.curr_bal"):
        enforce_query_policies(lineage, ["support"], APPROVED_TAGS, DEMO_POLICIES)


@pytest.mark.parametrize(
    "inference_sql",
    [
        "SELECT city FROM customers WHERE cust_nm = 'Anita Rao'",
        "SELECT city FROM customers WHERE mob_no = '9876543210'",
        "SELECT city FROM customers ORDER BY cust_nm DESC",
        "SELECT city FROM customers GROUP BY cust_nm",
        (
            "SELECT c.city FROM customers c "
            "INNER JOIN accounts a ON c.customer_id = a.customer_id "
            "WHERE a.curr_bal > 10000"
        ),
    ],
)
def test_inference_guard_blocks_where_order_group_on_deny_or_redact(inference_sql: str) -> None:
    """Queries referencing DENY or REDACT columns in WHERE/ORDER BY/GROUP BY are rejected."""
    parsed = validate_sql(inference_sql)
    lineage = resolve_query_lineage(parsed.ast, SCHEMA_MAP)
    with pytest.raises(QueryPolicyDeniedError, match="cannot reference restricted column"):
        enforce_query_policies(lineage, ["support"], APPROVED_TAGS, DEMO_POLICIES)


def test_valid_masked_query_passes_lineage_and_policy() -> None:
    """Permitted query with alias and PUBLIC filter resolves clean output decisions."""
    parsed = validate_sql(
        "SELECT c.city, c.mob_no AS phone FROM customers c WHERE c.city = 'Hyderabad'"
    )
    lineage = resolve_query_lineage(parsed.ast, SCHEMA_MAP)
    decisions = enforce_query_policies(lineage, ["support"], APPROVED_TAGS, DEMO_POLICIES)

    assert decisions["city"].action == "ALLOW"
    assert decisions["phone"].action == "MASK"
    assert decisions["phone"].method == "PARTIAL_MASK"
