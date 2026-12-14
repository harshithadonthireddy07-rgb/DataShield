"""Column lineage resolution and inference-attack guard for validated SELECT ASTs."""

from dataclasses import dataclass

from sqlglot import exp

from backend.app.services.policy_engine import (
    PolicyDecision,
    PolicyRule,
    evaluate_column_policy,
)
from backend.app.services.sql_validator import SQLValidationError


class QueryPolicyDeniedError(PermissionError):
    """Raised when a query violates column access or inference-protection policies."""


@dataclass(frozen=True)
class OutputColumnLineage:
    """Maps a single SELECT output column/alias back to its physical source column(s)."""

    output_name: str
    source_columns: list[tuple[str, str]]  # [(table_name, column_name), ...]


@dataclass(frozen=True)
class ClauseColumnRef:
    """Reference to a physical source column inside WHERE/ORDER BY/GROUP BY/HAVING/JOIN ON."""

    clause: str
    table_name: str
    column_name: str


@dataclass(frozen=True)
class LineageResult:
    """Resolved column lineage for an entire SELECT query."""

    tables_used: list[str]
    output_columns: list[OutputColumnLineage]
    clause_columns: list[ClauseColumnRef]


def _extract_table_aliases(
    root: exp.Select,
    schema_map: dict[str, set[str]],
) -> dict[str, str]:
    """Build alias -> canonical_table_name mapping from FROM and JOIN clauses."""
    alias_map: dict[str, str] = {}

    table_nodes: list[exp.Table] = []
    from_node = root.args.get("from_")
    if from_node and isinstance(from_node.this, exp.Table):
        table_nodes.append(from_node.this)
    for join in root.args.get("joins") or []:
        if isinstance(join.this, exp.Table):
            table_nodes.append(join.this)

    if not table_nodes:
        raise SQLValidationError("Could not resolve FROM table.")

    for tbl in table_nodes:
        raw_name = tbl.name
        canonical = raw_name.lower()
        if canonical not in schema_map:
            raise SQLValidationError(f"Unknown table: '{raw_name}'.")

        alias = (tbl.alias or raw_name).lower()
        if alias in alias_map:
            raise SQLValidationError(f"Duplicate table or alias: '{alias}'.")
        alias_map[alias] = canonical

    return alias_map


def _resolve_column_node(
    col_node: exp.Column,
    alias_map: dict[str, str],
    schema_map: dict[str, set[str]],
) -> tuple[str, str]:
    """Resolve an exp.Column to (canonical_table, canonical_column), rejecting ambiguity."""
    col_name = col_node.name.lower()
    table_ref = col_node.table.lower() if col_node.table else None

    if table_ref:
        if table_ref not in alias_map:
            raise SQLValidationError(f"Unknown table or alias '{col_node.table}' in column ref.")
        canonical_table = alias_map[table_ref]
        if col_name not in schema_map[canonical_table]:
            raise SQLValidationError(
                f"Unknown column '{col_node.name}' on table '{canonical_table}'."
            )
        return canonical_table, col_name

    # Unqualified column: must match exactly one table in FROM/JOIN
    matches = [tbl for tbl in set(alias_map.values()) if col_name in schema_map[tbl]]
    if len(matches) == 0:
        raise SQLValidationError(f"Unknown column: '{col_node.name}'.")
    if len(matches) > 1:
        raise SQLValidationError(
            f"Ambiguous column '{col_node.name}'; qualify it with a table name or alias."
        )
    return matches[0], col_name


def resolve_query_lineage(
    root: exp.Select,
    schema_map: dict[str, set[str]],
) -> LineageResult:
    """Resolve all SELECT output columns and clause columns to physical (table, column) pairs."""
    normalized_schema = {
        tbl.lower(): {col.lower() for col in cols} for tbl, cols in schema_map.items()
    }
    alias_map = _extract_table_aliases(root, normalized_schema)
    tables_used = sorted(set(alias_map.values()))

    output_columns: list[OutputColumnLineage] = []
    for expr in root.expressions:
        if isinstance(expr, exp.Alias):
            output_name = expr.alias
            inner = expr.this
        elif isinstance(expr, exp.Column):
            output_name = expr.name
            inner = expr
        else:
            output_name = expr.sql()
            inner = expr

        col_nodes = list(inner.find_all(exp.Column))
        if not col_nodes:
            raise SQLValidationError("Each SELECT projection must reference at least one column.")

        resolved_sources = [
            _resolve_column_node(c, alias_map, normalized_schema) for c in col_nodes
        ]
        output_columns.append(
            OutputColumnLineage(output_name=output_name, source_columns=resolved_sources)
        )

    clause_columns: list[ClauseColumnRef] = []
    clause_nodes: list[tuple[str, exp.Expression | None]] = [
        ("WHERE", root.args.get("where")),
        ("GROUP BY", root.args.get("group")),
        ("HAVING", root.args.get("having")),
        ("ORDER BY", root.args.get("order")),
    ]
    for join in root.args.get("joins") or []:
        clause_nodes.append(("JOIN ON", join.args.get("on")))

    for clause_name, node in clause_nodes:
        if node is None:
            continue
        for col_node in node.find_all(exp.Column):
            tbl, col = _resolve_column_node(col_node, alias_map, normalized_schema)
            clause_columns.append(
                ClauseColumnRef(clause=clause_name, table_name=tbl, column_name=col)
            )

    return LineageResult(
        tables_used=tables_used,
        output_columns=output_columns,
        clause_columns=clause_columns,
    )


def enforce_query_policies(
    lineage: LineageResult,
    role_names: list[str],
    approved_tags: dict[tuple[str, str], str | None],
    policies: list[PolicyRule],
) -> dict[str, PolicyDecision]:
    """Evaluate policies for all output and clause columns; block DENY and inference attacks."""
    # 1. Inference guard on WHERE / ORDER BY / GROUP BY / HAVING / JOIN ON
    for ref in lineage.clause_columns:
        tag = approved_tags.get((ref.table_name, ref.column_name))
        decision = evaluate_column_policy(
            role_names=role_names,
            table_name=ref.table_name,
            column_name=ref.column_name,
            approved_tag=tag,
            policies=policies,
        )
        if decision.blocks_inference_clauses:
            raise QueryPolicyDeniedError(
                f"Query rejected: {ref.clause} cannot reference restricted column "
                f"'{ref.table_name}.{ref.column_name}'."
            )

    # 2. Output projection policies
    output_decisions: dict[str, PolicyDecision] = {}
    for out_col in lineage.output_columns:
        if len(out_col.source_columns) != 1:
            raise SQLValidationError(
                f"Output '{out_col.output_name}' must map cleanly to a single source column."
            )
        tbl, col = out_col.source_columns[0]
        tag = approved_tags.get((tbl, col))
        decision = evaluate_column_policy(
            role_names=role_names,
            table_name=tbl,
            column_name=col,
            approved_tag=tag,
            policies=policies,
        )
        if decision.action == "DENY":
            raise QueryPolicyDeniedError(
                f"Query rejected: access to '{tbl}.{col}' is denied for your role."
            )
        output_decisions[out_col.output_name] = decision

    return output_decisions
