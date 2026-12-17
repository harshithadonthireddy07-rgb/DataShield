"""Employee Query Workbench — guided templates & constrained query builder."""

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
)


def _execute_and_render(client, payload: dict) -> None:
    """Execute query via FastAPI gateway and render masked results + audit metadata."""
    with st.spinner("Validating SQL, evaluating policies, and masking results..."):
        try:
            res = client.execute_query(payload)
        except APIError as exc:
            st.error(f"Query rejected ({exc.status_code}): {exc.detail}")
            return

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card("Rows Returned", res.get("row_count", len(res.get("rows", []))))
    with k2:
        render_kpi_card("Gateway Latency", f"{res.get('duration_ms', 0)} ms")
    with k3:
        render_kpi_card("Audit Event", f"#{res.get('audit_id', 'N/A')}", "Fail-closed logged")

    masking_map = res.get("masking_applied", {})
    if masking_map:
        badges = " ".join(
            f"<span style='margin-right: 0.5rem;'><code>{col}</code> {badge_html(action)}</span>"
            for col, action in masking_map.items()
        )
        st.markdown(
            f"<div style='margin: 0.75rem 0;'><strong>Applied Policies:</strong> {badges}</div>",
            unsafe_allow_html=True,
        )

    rows = res.get("rows", [])
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        render_empty_state("No Rows Returned", "The query executed cleanly and returned 0 rows.")


def main() -> None:
    client = require_authenticated_page("support", "analyst", "admin")
    user = st.session_state.get("current_user", {})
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

            if st.button("Run Template Query", type="primary"):
                _execute_and_render(
                    client,
                    {"template_id": tmpl["id"], "params": entered_params},
                )
        else:
            render_empty_state("No Templates Available", "Check backend connectivity.")

    with tab_builder:
        with st.container(border=True):
            c1, c2 = st.columns([1, 2])
            table = c1.selectbox("Table", SAFFRON_TABLES)
            available_cols = SAFFRON_TABLE_COLUMNS.get(table, [])
            default_cols = available_cols[:4] if len(available_cols) >= 4 else available_cols
            selected_cols = c2.multiselect(
                "Columns to Project",
                available_cols,
                default=default_cols,
            )
            limit = st.slider("Row Limit", min_value=1, max_value=500, value=25)

            if st.button("Execute Constrained Query", type="primary"):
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
                    )


main()
