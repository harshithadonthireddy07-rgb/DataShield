"""Employee Query Workbench — pre-approved templates & constrained query builder."""

import json

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page


def main() -> None:
    client = require_authenticated_page("support", "analyst", "admin")
    user = st.session_state.get("current_user", {})
    st.title("💼 Employee Query Workbench")
    st.caption(
        f"Active server-resolved roles: `{', '.join(user.get('roles', []))}` | "
        "All queries are validated and masked by the FastAPI gateway."
    )

    mode = st.radio(
        "Query Mode",
        ["Pre-Approved Templates", "Constrained Query Builder"],
        horizontal=True,
    )

    if mode == "Pre-Approved Templates":
        try:
            templates = client.list_query_templates()
        except APIError as exc:
            if exc.status_code == 404:
                st.info(
                    "Query execution endpoints (`/api/v1/queries/*`) will be active once "
                    "`masking_engine.py` (`TASK-014`/`TASK-015`) and `TASK-018` are merged."
                )
                return
            st.error(f"Failed to load templates ({exc.status_code}): {exc.detail}")
            return

        if not templates:
            st.info("No query templates available.")
            return

        tmpl_map = {t["name"]: t for t in templates}
        selected_name = st.selectbox("Select Template", list(tmpl_map.keys()))
        tmpl = tmpl_map[selected_name]
        st.caption(tmpl.get("description", ""))
        params_raw = st.text_input("Parameters JSON", value="{}")

        if st.button("Run Template Query", type="primary"):
            try:
                params = json.loads(params_raw)
            except json.JSONDecodeError:
                st.error("Parameters must be valid JSON.")
                return
            _execute_and_render(
                client,
                {"template_id": tmpl["id"], "params": params},
            )
    else:
        with st.form("constrained_builder"):
            table = st.selectbox(
                "Table",
                [
                    "customers",
                    "accounts",
                    "cards",
                    "transactions",
                    "kyc_records",
                    "loan_applications",
                    "support_tickets",
                    "branches",
                    "international_customers",
                ],
            )
            columns_raw = st.text_input(
                "Columns (comma-separated)",
                value="customer_id, cust_nm, mob_no, city",
            )
            limit = st.number_input("Row Limit", min_value=1, max_value=500, value=25)
            submitted = st.form_submit_button("Execute Constrained Query", type="primary")

        if submitted:
            cols = [c.strip() for c in columns_raw.split(",") if c.strip()]
            if not cols:
                st.error("Specify at least one column.")
                return
            _execute_and_render(
                client,
                {
                    "builder": {
                        "table": table,
                        "columns": cols,
                        "limit": int(limit),
                    }
                },
            )


def _execute_and_render(client, payload: dict) -> None:
    try:
        res = client.execute_query(payload)
        st.success(
            f"Query executed | Rows: {len(res.get('rows', []))} | "
            f"Audit ID: #{res.get('audit_id', 'N/A')}"
        )
        if res.get("masking_applied"):
            st.caption(f"Masking applied: `{res['masking_applied']}`")
        st.dataframe(pd.DataFrame(res.get("rows", [])), use_container_width=True, hide_index=True)
    except APIError as exc:
        if exc.status_code == 404:
            st.info(
                "Query execution endpoint (`/api/v1/queries/execute`) will be active once "
                "`masking_engine.py` (`TASK-014`/`TASK-015`) and `TASK-018` are merged."
            )
        else:
            st.error(f"Query rejected ({exc.status_code}): {exc.detail}")


main()
