"""Governance Overview page — executive posture, policy coverage, and recent activity."""

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page
from frontend.components.ui import render_empty_state, render_kpi_card, render_page_header


def main() -> None:
    client = require_authenticated_page("admin")
    render_page_header(
        title="Governance Overview",
        subtitle=(
            "Monitor target data sources, masking policy coverage, and gateway audit activity."
        ),
        breadcrumb="GOVERNANCE · OVERVIEW",
        badge="ADMIN",
    )

    try:
        with st.spinner("Loading governance posture..."):
            sources = client.list_sources()
            policies = client.list_policies()
            audits = client.list_audit_events(limit=25)
    except APIError as exc:
        st.error(f"Failed to load overview ({exc.status_code}): {exc.detail}")
        return

    enabled_policies = [p for p in policies if p.get("enabled")]
    denied_count = sum(1 for a in audits if a.get("decision") == "DENIED")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Data Sources", len(sources), "Read-only target DBs")
    with c2:
        render_kpi_card("Active Policies", len(enabled_policies), f"{len(policies)} total rules")
    with c3:
        render_kpi_card("Recent Audit Events", len(audits), "Last 25 recorded events")
    with c4:
        render_kpi_card("Denied Attempts", denied_count, "Blocked by policy/validator")

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    left, right = st.columns([1, 1.6], gap="large")
    with left:
        with st.container(border=True):
            st.markdown("#### Policy Coverage by Role")
            if enabled_policies:
                role_counts: dict[str, int] = {}
                for pol in enabled_policies:
                    r = pol["role_name"]
                    role_counts[r] = role_counts.get(r, 0) + 1
                cov_df = pd.DataFrame(
                    [{"Role": k, "Active Rules": v} for k, v in sorted(role_counts.items())]
                )
                st.dataframe(cov_df, use_container_width=True, hide_index=True)
            else:
                render_empty_state(
                    "No Active Policies",
                    "Configure role policies under Governance -> Role Policies.",
                )

    with right:
        with st.container(border=True):
            st.markdown("#### Recent Gateway & Admin Activity")
            if audits:
                formatted = [
                    {
                        "Time (UTC)": str(a["timestamp"])[:19].replace("T", " "),
                        "Actor": a["actor"],
                        "Role(s)": a["roles_snapshot"],
                        "Decision": a["decision"],
                        "Rows": a["row_count"],
                        "Latency (ms)": a["duration_ms"],
                    }
                    for a in audits[:10]
                ]
                st.dataframe(
                    pd.DataFrame(formatted), use_container_width=True, hide_index=True
                )
            else:
                render_empty_state(
                    "No Audit Events Yet",
                    "Audit records appear automatically when queries or admin changes occur.",
                )


main()
