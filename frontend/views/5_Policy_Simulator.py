"""Policy Simulator page — side-by-side role preview on one synthetic record."""

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page
from frontend.components.schema_catalog import SAFFRON_TABLES
from frontend.components.ui import render_empty_state, render_page_header


def main() -> None:
    client = require_authenticated_page("admin")
    render_page_header(
        title="Policy Simulator",
        subtitle=(
            "Preview how active masking policies transform the same synthetic record "
            "across multiple roles before employees run queries."
        ),
        breadcrumb="GOVERNANCE · POLICY SIMULATOR",
    )

    try:
        sources = client.list_sources()
    except APIError as exc:
        st.error(f"Failed to load data sources ({exc.status_code}): {exc.detail}")
        return

    if not sources:
        render_empty_state(
            "No Data Sources Available",
            "Configure a target database source before running policy simulations.",
        )
        return

    with st.container(border=True):
        c1, c2, c3 = st.columns([1.2, 1.2, 1.6])
        source_map = {s["name"]: s["id"] for s in sources}
        selected_source = c1.selectbox("Target Source", list(source_map.keys()))
        table_choice = c2.selectbox("Table", SAFFRON_TABLES + ["Custom..."])
        if table_choice == "Custom...":
            table_name = c2.text_input("Custom Table Name", value="customers")
        else:
            table_name = table_choice

        roles = c3.multiselect(
            "Roles to Compare",
            ["support", "analyst", "auditor"],
            default=["support", "analyst"],
        )

        run_sim = st.button("Run Simulation", type="primary")

    if run_sim:
        if not roles:
            st.error("Select at least one role to simulate.")
            return
        with st.spinner(f"Simulating policies on {table_name}..."):
            try:
                result = client.simulate_policy(
                    {
                        "source_id": source_map[selected_source],
                        "table_name": table_name.strip(),
                        "roles": roles,
                    }
                )
            except APIError as exc:
                st.error(f"Simulation failed ({exc.status_code}): {exc.detail}")
                return

        comparisons = result.get("comparisons", [])
        if not comparisons:
            render_empty_state(
                "No Sample Row Available",
                f"Table '{result.get('table_name', table_name)}' returned no rows.",
            )
            return

        st.markdown(f"#### Side-by-Side Preview: `{result['table_name']}`")
        st.dataframe(pd.DataFrame(comparisons), use_container_width=True, hide_index=True)


main()
