"""Secure query execution service: validate -> lineage -> policy -> mask -> audit."""

import time
from dataclasses import dataclass
from typing import Any

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.db.metadata_models import ColumnClassification, DataSource, MaskingPolicy, User
from backend.app.db.repositories.discovery_repo import get_latest_completed_scan_run
from backend.app.db.target_engine import (
    create_readonly_target_engine,
    resolve_source_url,
    sqlite_query_deadline,
)
from backend.app.schemas.queries import ConstrainedBuilderSpec, QueryTemplateRead
from backend.app.services.audit_service import record_audit_event
from backend.app.services.column_lineage import (
    QueryPolicyDeniedError,
    enforce_query_policies,
    resolve_query_lineage,
)
from backend.app.services.masking_engine import mask_value
from backend.app.services.policy_engine import PolicyDecision, rules_from_orm
from backend.app.services.sql_validator import SQLValidationError, validate_sql


@dataclass(frozen=True)
class QueryTemplateDef:
    """Definition of a pre-approved query template."""

    id: str
    name: str
    description: str
    sql: str
    default_params: dict[str, Any]


QUERY_TEMPLATES: dict[str, QueryTemplateDef] = {
    "customer_contact_summary": QueryTemplateDef(
        id="customer_contact_summary",
        name="Customer Contact Summary",
        description="View customer ID, name, phone, email, city, and segment (masked by role).",
        sql=(
            "SELECT customer_id, cust_nm, mob_no, emailid, city, segment "
            "FROM customers LIMIT 25"
        ),
        default_params={},
    ),
    "customer_by_city": QueryTemplateDef(
        id="customer_by_city",
        name="Customers by City",
        description="Filter customers by city using a bound parameter (:city).",
        sql=(
            "SELECT customer_id, cust_nm, mob_no, city, segment "
            "FROM customers WHERE city = :city LIMIT 25"
        ),
        default_params={"city": "Hyderabad"},
    ),
    "customer_accounts_overview": QueryTemplateDef(
        id="customer_accounts_overview",
        name="Customer Accounts Overview",
        description="Join customers with accounts to inspect account types and balances.",
        sql=(
            "SELECT c.customer_id, c.cust_nm, a.account_no, a.acct_type, "
            "a.curr_bal, a.acct_status "
            "FROM customers c INNER JOIN accounts a ON c.customer_id = a.customer_id "
            "LIMIT 25"
        ),
        default_params={},
    ),
    "card_support_lookup": QueryTemplateDef(
        id="card_support_lookup",
        name="Card Support Lookup",
        description="Join customers with cards to inspect card number, network, and status.",
        sql=(
            "SELECT c.customer_id, c.cust_nm, cd.CARD_NO, cd.CARD_NETWORK, cd.CARD_STATUS "
            "FROM customers c INNER JOIN cards cd ON c.customer_id = cd.CUSTOMER_ID "
            "LIMIT 25"
        ),
        default_params={},
    ),
    "recent_transactions": QueryTemplateDef(
        id="recent_transactions",
        name="Recent Transactions",
        description="Inspect transaction IDs, account numbers, amounts, and channels.",
        sql=(
            "SELECT txn_id, account_no, txn_ts, amount_inr, dr_cr, channel, txn_status "
            "FROM transactions LIMIT 25"
        ),
        default_params={},
    ),
    "support_tickets_queue": QueryTemplateDef(
        id="support_tickets_queue",
        name="Support Tickets Queue",
        description="View support tickets by channel, category, priority, and status.",
        sql=(
            "SELECT ticket_id, customer_id, channel, category, priority, status "
            "FROM support_tickets LIMIT 25"
        ),
        default_params={},
    ),
}


def list_query_templates() -> list[QueryTemplateRead]:
    """Return all pre-approved query templates."""
    return [
        QueryTemplateRead(
            id=t.id,
            name=t.name,
            description=t.description,
            default_params=t.default_params,
        )
        for t in QUERY_TEMPLATES.values()
    ]


def _quote_ident(identifier: str, dialect: str) -> str:
    if dialect == "mysql":
        return f"`{identifier.replace('`', '``')}`"
    return f'"{identifier.replace(chr(34), chr(34) * 2)}"'


def build_constrained_sql(
    builder: ConstrainedBuilderSpec,
    schema_map: dict[str, set[str]],
    dialect: str,
) -> str:
    """Safely construct a SELECT query from validated table/column identifiers."""
    table_lower = builder.table.strip().lower()
    if table_lower not in schema_map:
        raise SQLValidationError(f"Unknown table: '{builder.table}'.")

    valid_cols = schema_map[table_lower]
    quoted_cols: list[str] = []
    for raw_col in builder.columns:
        col_clean = raw_col.strip()
        if col_clean.lower() not in valid_cols:
            raise SQLValidationError(f"Unknown column '{col_clean}' on table '{table_lower}'.")
        quoted_cols.append(_quote_ident(col_clean, dialect))

    quoted_table = _quote_ident(table_lower, dialect)
    return f"SELECT {', '.join(quoted_cols)} FROM {quoted_table} LIMIT {int(builder.limit)}"


def _load_approved_tags(db: Session, source_id: int) -> dict[tuple[str, str], str | None]:
    """Load approved/overridden tags from the latest COMPLETED scan; unreviewed -> None (DENY)."""
    latest_scan = get_latest_completed_scan_run(db, source_id)
    if latest_scan is None:
        return {}
    rows = (
        db.query(ColumnClassification)
        .filter(
            ColumnClassification.source_id == source_id,
            ColumnClassification.scan_run_id == latest_scan.id,
        )
        .all()
    )
    tags: dict[tuple[str, str], str | None] = {}
    for row in rows:
        key = (row.table_name.lower(), row.column_name.lower())
        if row.review_status in {"APPROVED", "OVERRIDDEN"} and row.approved_tag:
            tags[key] = row.approved_tag
        else:
            tags[key] = None
    return tags


def _summarize_masking(decisions: dict[str, PolicyDecision]) -> dict[str, str]:
    """Create a concise {output_col: action_or_method} map for audit & response metadata."""
    summary: dict[str, str] = {}
    for col_name, dec in decisions.items():
        summary[col_name] = "ALLOW" if dec.action == "ALLOW" else (dec.method or dec.action)
    return summary


def execute_gateway_query(
    db: Session,
    *,
    user: User,
    source: DataSource,
    template_id: str | None = None,
    builder: ConstrainedBuilderSpec | None = None,
    raw_sql: str | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate, authorize, execute read-only, mask in-memory, and fail-closed audit a query."""
    start = time.perf_counter()
    settings = get_settings()
    role_names = sorted(r.role_name for r in user.roles)
    bound_params = dict(params or {})

    target_url = resolve_source_url(source.secret_reference)
    target_engine = create_readonly_target_engine(
        target_url,
        timeout_seconds=settings.query_timeout_seconds,
    )

    try:
        inspector = inspect(target_engine)
        schema_map = {
            tbl.lower(): {col["name"].lower() for col in inspector.get_columns(tbl)}
            for tbl in inspector.get_table_names()
        }

        if template_id:
            if template_id not in QUERY_TEMPLATES:
                raise SQLValidationError(f"Unknown query template: '{template_id}'.")
            tmpl = QUERY_TEMPLATES[template_id]
            sql_to_run = tmpl.sql
            merged = dict(tmpl.default_params)
            merged.update(bound_params)
            bound_params = merged
        elif builder is not None:
            sql_to_run = build_constrained_sql(builder, schema_map, source.dialect)
        elif raw_sql is not None:
            sql_to_run = raw_sql
        else:
            raise SQLValidationError("Specify template_id, builder, or sql.")

        try:
            validated = validate_sql(
                sql_to_run,
                dialect=source.dialect,
                max_rows=settings.max_query_rows,
            )
            lineage = resolve_query_lineage(validated.ast, schema_map)
            approved_tags = _load_approved_tags(db, source.id)
            orm_policies = db.query(MaskingPolicy).filter(MaskingPolicy.enabled.is_(True)).all()
            policy_rules = rules_from_orm(orm_policies)
            decisions = enforce_query_policies(
                lineage=lineage,
                role_names=role_names,
                approved_tags=approved_tags,
                policies=policy_rules,
            )
        except (SQLValidationError, QueryPolicyDeniedError):
            duration_ms = int((time.perf_counter() - start) * 1000)
            record_audit_event(
                db,
                actor=user.username,
                roles=role_names,
                source_name=source.name,
                query_or_action=sql_to_run,
                tables_columns={},
                decision="DENIED",
                masking_actions={},
                row_count=0,
                duration_ms=duration_ms,
            )
            raise

        with target_engine.connect() as conn:
            with sqlite_query_deadline(conn, settings.query_timeout_seconds):
                result = conn.execute(text(validated.normalized_sql), bound_params)
                col_names = list(result.keys())
                raw_rows = result.fetchall()

        masked_rows: list[dict[str, Any]] = []
        for row in raw_rows:
            masked_row: dict[str, Any] = {}
            for idx, col_name in enumerate(col_names):
                decision = decisions[col_name]
                method = "ALLOW" if decision.action == "ALLOW" else (decision.method or "REDACT")
                masked_row[col_name] = mask_value(
                    row[idx],
                    method=method,
                    params=decision.params,
                    hmac_secret=settings.hmac_secret_key,
                )
            masked_rows.append(masked_row)

        masking_summary = _summarize_masking(decisions)
        overall_decision = (
            "ALLOWED" if all(v == "ALLOW" for v in masking_summary.values()) else "MASKED"
        )
        duration_ms = int((time.perf_counter() - start) * 1000)
        tables_cols_map: dict[str, list[str]] = {}
        for out_col in lineage.output_columns:
            for tbl, col in out_col.source_columns:
                tables_cols_map.setdefault(tbl, []).append(col)

        audit_event = record_audit_event(
            db,
            actor=user.username,
            roles=role_names,
            source_name=source.name,
            query_or_action=validated.normalized_sql,
            tables_columns=tables_cols_map,
            decision=overall_decision,
            masking_actions=masking_summary,
            row_count=len(masked_rows),
            duration_ms=duration_ms,
        )

        return {
            "columns": col_names,
            "rows": masked_rows,
            "masking_applied": masking_summary,
            "audit_id": audit_event.id,
            "row_count": len(masked_rows),
            "duration_ms": duration_ms,
        }
    finally:
        target_engine.dispose()
