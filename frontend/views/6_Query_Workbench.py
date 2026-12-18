"""Query Workbench — flagship guided templates, constrained builder & security pipeline."""

import html

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page
from frontend.components.schema_catalog import SAFFRON_TABLE_COLUMNS, SAFFRON_TABLES
from frontend.components.ui import (
    badge_html,
    render_empty_state,
    render_kpi_card,
    render_page_header,
    render_section_header,
    render_security_pipeline,
)

ACTION_DESCRIPTIONS = {
    "ALLOW": "Permitted unmasked for this role",
    "REDACT": "Replaced with [REDACTED]",
    "PARTIAL_MASK": "Partially masked preserving format",
    "HMAC_PSEUDONYM": "Deterministic HMAC-SHA256 pseudonym",
    "NUMERIC_BUCKET": "Grouped into numeric range bucket",
    "NUMERIC_ROUND": "Rounded to configured precision",
    "DENY": "Access denied by role policy",
}


def _build_pipeline_steps(
    username: str,
    roles: list[str],
    res: dict | None = None,
    error: APIError | None = None,
) -> list[dict[str, str]]:
    """Build the 5-stage DataShield security pipeline visualization data."""
    role_str = ", ".join(roles) or "none"
    if error is not None:
        is_sql_err = error.status_code == 400
        is_policy_err = error.status_code == 403
        return [
            {
                "index": "01 · PASSED",
                "name": "Identity Verification",
                "detail": f"{username} ({role_str})",
                "status": "passed",
            },
            {
                "index": "02 · BLOCKED" if is_sql_err else "02 · PASSED",
                "name": "SQL Validation",
                "detail": "Blocked by AST / inference guard"
                if is_sql_err
                else "SQLGlot AST verified",
                "status": "blocked" if is_sql_err else "passed",
            },
            {
                "index": "03 · BLOCKED"
                if is_policy_err
                else ("03 · SKIPPED" if is_sql_err else "03 · CHECKED"),
                "name": "Policy Evaluation",
                "detail": "Denied by role policy" if is_policy_err else "Evaluated server-side",
                "status": "blocked" if is_policy_err else "passed",
            },
            {
                "index": "04 · HALTED",
                "name": "Masking",
                "detail": "No rows returned",
                "status": "blocked",
            },
            {
                "index": "05 · LOGGED",
                "name": "Audit Recording",
                "detail": "Denial recorded fail-closed",
                "status": "passed",
            },
        ]

    masking_map = (res or {}).get("masking_applied", {})
    masked_cnt = sum(1 for a in masking_map.values() if a != "ALLOW")
    allowed_cnt = sum(1 for a in masking_map.values() if a == "ALLOW")
    audit_id = (res or {}).get("audit_id", "N/A")
    return [
        {
            "index": "01 · VERIFIED",
            "name": "Identity Verification",
            "detail": f"{username} ({role_str})",
            "status": "passed",
        },
        {
            "index": "02 · VALIDATED",
            "name": "SQL Validation",
            "detail": "SQLGlot read-only AST & guard",
            "status": "passed",
        },
        {
            "index": "03 · EVALUATED",
            "name": "Policy Evaluation",
            "detail": f"{len(masking_map)} column rules resolved",
            "status": "passed",
        },
        {
            "index": "04 · MASKED",
            "name": "Masking",
            "detail": f"{masked_cnt} masked · {allowed_cnt} allowed",
            "status": "passed",
        },
        {
            "index": "05 · RECORDED",
            "name": "Audit Recording",
            "detail": f"Audit #{audit_id} committed",
            "status": "passed",
        },
    ]


def _execute_and_render(client, payload: dict, username: str, roles: list[str]) -> None:
    """Execute query via FastAPI gateway and render pipeline, masked results, and audit metadata."""
    with st.status("Executing through DataShield Security Gateway...", expanded=True) as status:
        st.write("Verifying JWT identity & server-resolved role...")
        st.write("Validating query structure and evaluating column policies...")
        try:
            res = client.execute_query(payload)
            status.update(
                label=f"Gateway execution complete · Audit #{res.get('audit_id', 'N/A')}",
                state="complete",
                expanded=False,
            )
        except APIError as exc:
            status.update(
                label=f"Gateway blocked request ({exc.status_code})",
                state="error",
                expanded=False,
            )
            render_section_header("Security Enforcement Pipeline")
            render_security_pipeline(_build_pipeline_steps(username, roles, error=exc))
            st.error(f"Query rejected ({exc.status_code}): {exc.detail}")
            return

    render_section_header(
        "Security Enforcement Pipeline",
        "Every query passes five server-side security gates before results reach the browser.",
    )
    render_security_pipeline(_build_pipeline_steps(username, roles, res=res))

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(
            "Rows Returned",
            res.get("row_count", len(res.get("rows", []))),
            "In-memory masked rows",
            tone="navy",
        )
    with k2:
        render_kpi_card(
            "Gateway Latency",
            f"{res.get('duration_ms', 0)} ms",
            "End-to-end enforcement",
            tone="blue",
        )
    with k3:
        render_kpi_card(
            "Audit Event",
            f"#{res.get('audit_id', 'N/A')}",
            "Fail-closed logged (zero raw PII)",
            tone="teal",
        )

    masking_map = res.get("masking_applied", {})
    if masking_map:
        with st.container(border=True):
            st.markdown("**Masking & Policy Actions Applied**")
            policy_rows = [
                {
                    "Column": col,
                    "Applied Action": action,
                    "Policy Behavior": ACTION_DESCRIPTIONS.get(action, "Enforced by gateway"),
                }
                for col, action in masking_map.items()
            ]
            badges = " ".join(
                f"<span style='display:inline-block; margin: 0.2rem 0.5rem 0.2rem 0;'>"
                f"<code>{html.escape(col)}</code> {badge_html(action)}</span>"
                for col, action in masking_map.items()
            )
            st.markdown(badges, unsafe_allow_html=True)
            with st.expander("View Column Policy Breakdown"):
                st.dataframe(pd.DataFrame(policy_rows), use_container_width=True, hide_index=True)

    render_section_header("Masked Query Results")
    rows = res.get("rows", [])
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        render_empty_state("No Rows Returned", "The query executed cleanly and returned 0 rows.")


def main() -> None:
    client = require_authenticated_page("support", "analyst", "admin")
    user = st.session_state.get("current_user", {})
    username = str(user.get("username", "user"))
    roles = user.get("roles", [])
    primary_role = roles[0].upper() if roles else "EMPLOYEE"

    render_page_header(
        title="Query Workbench",
        subtitle=(
            "Run pre-approved templates or build constrained queries. "
            "All SQL is validated via SQLGlot and dynamically masked by the FastAPI gateway."
        ),
        breadcrumb="OPERATIONS · QUERY WORKBENCH",
        badge=primary_role,
    )

    tab_tmpl, tab_builder = st.tabs(["Pre-Approved Templates", "Constrained Query Builder"])

    with tab_tmpl:
        try:
            templates = client.list_query_templates()
        except APIError as exc:
            st.error(f"Failed to load templates ({exc.status_code}): {exc.detail}")
            templates = []

        if templates:
            with st.container(border=True):
                tmpl_map = {t["name"]: t for t in templates}
                selected_name = st.selectbox("Select Query Template", list(tmpl_map.keys()))
                tmpl = tmpl_map[selected_name]
                st.caption(tmpl.get("description", ""))

                default_params = tmpl.get("default_params") or {}
                entered_params: dict[str, str] = {}
                if default_params:
                    st.markdown("**Template Parameters**")
                    cols = st.columns(len(default_params))
                    for idx, (pkey, pval) in enumerate(default_params.items()):
                        entered_params[pkey] = cols[idx].text_input(
                            pkey, value=str(pval), key=f"tmpl_param_{tmpl['id']}_{pkey}"
                        )

                run_tmpl = st.button("Run Template Query", type="primary")

            if run_tmpl:
                _execute_and_render(
                    client,
                    {"template_id": tmpl["id"], "params": entered_params},
                    username=username,
                    roles=roles,
                )
        else:
            render_empty_state("No Templates Available", "Check backend connectivity.")

    with tab_builder:
        with st.container(border=True):
            c1, c2 = st.columns([1, 2])
            table = c1.selectbox("Target Table", SAFFRON_TABLES)
            available_cols = SAFFRON_TABLE_COLUMNS.get(table, [])
            default_cols = available_cols[:4] if len(available_cols) >= 4 else available_cols
            selected_cols = c2.multiselect(
                "Columns to Project",
                available_cols,
                default=default_cols,
            )
            limit = st.slider("Row Limit", min_value=1, max_value=500, value=25)

            if selected_cols:
                preview_cols = ", ".join(selected_cols)
                st.caption("Constrained Query Preview (compiled & validated server-side):")
                st.code(f"SELECT {preview_cols}\nFROM {table}\nLIMIT {int(limit)};", language="sql")

            run_builder = st.button("Execute Constrained Query", type="primary")

        if run_builder:
            if not selected_cols:
                st.error("Select at least one column.")
            else:
                _execute_and_render(
                    client,
                    {
                        "builder": {
                            "table": table,
                            "columns": selected_cols,
                            "limit": int(limit),
                        }
                    },
                    username=username,
                    roles=roles,
                )


main()
