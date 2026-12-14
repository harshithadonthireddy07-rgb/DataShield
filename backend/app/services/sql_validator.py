"""SQLGlot-based SQL AST validator (enforces strict SELECT-only allowlist)."""

from dataclasses import dataclass

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError


class SQLValidationError(ValueError):
    """Raised when a submitted SQL query violates the allowed safe SQL subset."""


@dataclass(frozen=True)
class ValidatedSQL:
    """Validated single-SELECT SQL query and parsed AST."""

    normalized_sql: str
    ast: exp.Select
    dialect: str


def _map_dialect(dialect: str) -> str:
    """Map SQLAlchemy dialect name to SQLGlot dialect name."""
    lowered = dialect.lower()
    if lowered.startswith("postgres"):
        return "postgres"
    if lowered == "sqlite":
        return "sqlite"
    raise SQLValidationError(f"Unsupported SQL dialect: {dialect}")


def validate_sql(sql: str, dialect: str = "sqlite", max_rows: int = 500) -> ValidatedSQL:
    """Parse and validate SQL against the strict read-only SELECT allowlist."""
    if not sql or not sql.strip():
        raise SQLValidationError("SQL query must not be empty.")

    sg_dialect = _map_dialect(dialect)
    try:
        expressions = sqlglot.parse(sql, read=sg_dialect)
    except ParseError as exc:
        raise SQLValidationError("Invalid SQL syntax.") from exc

    if len(expressions) != 1 or expressions[0] is None:
        raise SQLValidationError("Only a single SQL statement is permitted.")

    root = expressions[0]
    if not isinstance(root, exp.Select):
        raise SQLValidationError("Only SELECT queries are permitted.")

    if root.args.get("with_") is not None:
        raise SQLValidationError("CTEs (WITH clauses) are not permitted.")

    # Reject UNION / INTERSECT / EXCEPT or nested subqueries
    for node in root.walk():
        if node is not root and isinstance(node, (exp.Select, exp.Subquery, exp.Union)):
            raise SQLValidationError("Subqueries and set operations are not permitted.")
        if isinstance(node, exp.Star):
            raise SQLValidationError(
                "Wildcard SELECT * is not permitted; specify explicit columns."
            )

    # Validate FROM and JOINs (only FROM + INNER/plain JOIN allowed)
    if root.args.get("from_") is None:
        raise SQLValidationError("Query must specify a FROM table.")

    for join in root.args.get("joins") or []:
        kind = (join.args.get("kind") or "").upper()
        side = (join.args.get("side") or "").upper()
        if kind in {"CROSS", "NATURAL"} or side in {"LEFT", "RIGHT", "FULL", "OUTER"}:
            raise SQLValidationError("Only INNER JOINs are permitted in the MVP gateway.")
        if join.args.get("on") is None:
            raise SQLValidationError("JOIN must include an explicit ON condition.")

    # Enforce maximum row limit
    limit_node = root.args.get("limit")
    if limit_node is None:
        root.set("limit", exp.Limit(expression=exp.Literal.number(max_rows)))
    else:
        limit_expr = limit_node.expression
        if not isinstance(limit_expr, exp.Literal) or not limit_expr.is_int:
            raise SQLValidationError("LIMIT must be a positive integer literal.")
        requested_limit = int(limit_expr.this)
        if requested_limit <= 0:
            raise SQLValidationError("LIMIT must be greater than zero.")
        if requested_limit > max_rows:
            limit_node.set("expression", exp.Literal.number(max_rows))

    return ValidatedSQL(
        normalized_sql=root.sql(dialect=sg_dialect),
        ast=root,
        dialect=sg_dialect,
    )
