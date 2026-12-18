"""Policy Simulator — flagship side-by-side role comparison on a synthetic/sample record."""

import html

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page
from frontend.components.schema_catalog import SAFFRON_TABLES
from frontend.components.ui import (
    badge_html,
    render_empty_state,
    render_kpi_card,
    render_page_header,
    render_section_header,
)


def _policy_reason(approved_tag: str, action: str) -> str:
    """Derive a clear human-readable policy reason from the tag and resolved action."""
    if approved_tag.startswith("UNREVIEWED"):
        return "Unreviewed column — fail-closed default DENY"
    if action == "DENY":
        return f"Denied by role policy for {approved_tag}"
    if action == "ALLOW":
        return f"Permitted unmasked ({approved_tag})"
    return f"Masked via {action} ({approved_tag})"


def main() -> None:
    client = require_authenticated_page("admin")
    render_page_header(
        title="Policy Simulator",
        subtitle=(
            "Compare how active masking policies transform the same record across Support, "
            "Analyst, and Auditor roles side by side before employees execute queries."
        ),
        breadcrumb="GOVERNANCE · POLICY SIMULATOR",
        badge="ADMIN",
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

        run_sim = st.button("Run Side-by-Side Simulation", type="primary")

    if run_sim:
        if not roles:
            st.error("Select at least one role to simulate.")
            return
        with st.spinner(f"Simulating active policies on {table_name}..."):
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

        render_section_header(
            f"Side-by-Side Role Comparison · {result['table_name']}",
            (
                "Each card shows visible fields, applied masking methods, "
                "denied fields, and policy reasons."
            ),
        )

        role_cols = st.columns(len(roles), gap="medium")
        for idx, role_name in enumerate(roles):
            action_key = f"{role_name}_action"
            output_key = f"{role_name}_output"
            allowed_cnt = sum(1 for row in comparisons if row.get(action_key) == "ALLOW")
            denied_cnt = sum(1 for row in comparisons if row.get(action_key) == "DENY")
            masked_cnt = len(comparisons) - allowed_cnt - denied_cnt

            with role_cols[idx]:
                with st.container(border=True):
                    st.markdown(
                        "<div style='display:flex; justify-content:space-between;"
                        " align-items:center;'>"
                        "<span style='font-size:1.05rem; font-weight:700; color:#102A43;'>"
                        f"{html.escape(role_name.upper())}</span>"
                        f"{badge_html(role_name.upper())}</div>",
                        unsafe_allow_html=True,
                    )
                    st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)
                    m1, m2, m3 = st.columns(3)
                    with m1:
                        render_kpi_card("Allowed", allowed_cnt, tone="success")
                    with m2:
                        render_kpi_card("Masked", masked_cnt, tone="warning")
                    with m3:
                        render_kpi_card("Denied", denied_cnt, tone="danger")

                    st.markdown("<div style='height: 0.65rem;'></div>", unsafe_allow_html=True)

                    role_rows = [
                        {
                            "Field": row["column"],
                            "Tag": row["approved_tag"],
                            "Method": row.get(action_key, "DENY"),
                            "Simulated Output": str(row.get(output_key, "DENIED")),
                            "Policy Reason": _policy_reason(
                                str(row["approved_tag"]), str(row.get(action_key, "DENY"))
                            ),
                        }
                        for row in comparisons
                    ]
                    st.dataframe(
                        pd.DataFrame(role_rows),
                        use_container_width=True,
                        hide_index=True,
                        height=380,
                    )

        with st.expander("Full Comparison Matrix"):
            st.dataframe(pd.DataFrame(comparisons), use_container_width=True, hide_index=True)


main()
