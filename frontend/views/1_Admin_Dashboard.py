"""Admin Dashboard — Security Governance Control Centre."""

import altair as alt
import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page
from frontend.components.ui import (
    badge_html,
    render_empty_state,
    render_kpi_card,
    render_page_header,
    render_section_header,
)


def _chart_classification_distribution(classifications: list[dict]) -> alt.Chart:
    """Build an Altair bar chart of effective sensitivity tag distribution."""
    tag_counts: dict[str, int] = {}
    for item in classifications:
        tag = item.get("approved_tag") or item.get("proposed_tag") or "UNCLASSIFIED"
        tag_counts[tag] = tag_counts.get(tag, 0) + 1

    df = pd.DataFrame([{"Tag": k, "Columns": v} for k, v in sorted(tag_counts.items())])
    color_scale = alt.Scale(
        domain=["PII_HIGH", "FINANCIAL_CONFIDENTIAL", "PUBLIC", "UNCLASSIFIED"],
        range=["#DC2626", "#2563EB", "#0F766E", "#64748B"],
    )
    return (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4, height=26)
        .encode(
            x=alt.X("Columns:Q", title="Discovered Columns"),
            y=alt.Y("Tag:N", sort="-x", title=None),
            color=alt.Color("Tag:N", scale=color_scale, legend=None),
            tooltip=["Tag:N", "Columns:Q"],
        )
        .properties(height=180)
    )


def _chart_policy_coverage(policies: list[dict]) -> alt.Chart:
    """Build an Altair stacked bar chart of active policy rules by role and action."""
    rows = [{"Role": p["role_name"], "Action": p["action"]} for p in policies if p.get("enabled")]
    df = pd.DataFrame(rows)
    agg = df.groupby(["Role", "Action"], as_index=False).size().rename(columns={"size": "Rules"})
    color_scale = alt.Scale(
        domain=["ALLOW", "MASK", "DENY"],
        range=["#059669", "#D97706", "#DC2626"],
    )
    return (
        alt.Chart(agg)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("Role:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Rules:Q", title="Active Rules"),
            color=alt.Color("Action:N", scale=color_scale, legend=alt.Legend(orient="bottom")),
            tooltip=["Role:N", "Action:N", "Rules:Q"],
        )
        .properties(height=210)
    )


def _chart_audit_activity(audits: list[dict]) -> alt.Chart:
    """Build an Altair bar chart of gateway & admin audit decisions."""
    counts: dict[str, int] = {}
    for ev in audits:
        dec = ev.get("decision", "UNKNOWN")
        counts[dec] = counts.get(dec, 0) + 1

    df = pd.DataFrame([{"Decision": k, "Events": v} for k, v in sorted(counts.items())])
    color_scale = alt.Scale(
        domain=["ALLOWED", "MASKED", "DENIED"],
        range=["#059669", "#D97706", "#DC2626"],
    )
    return (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4, height=22)
        .encode(
            x=alt.X("Events:Q", title="Audit Events"),
            y=alt.Y("Decision:N", sort="-x", title=None),
            color=alt.Color(
                "Decision:N",
                scale=color_scale,
                legend=None,
            ),
            tooltip=["Decision:N", "Events:Q"],
        )
        .properties(height=210)
    )


def main() -> None:
    client = require_authenticated_page("admin")
    render_page_header(
        title="Security Governance Control Centre",
        subtitle=(
            "Real-time posture across connected data sources, schema discovery, "
            "role masking policies, and gateway audit activity."
        ),
        breadcrumb="GOVERNANCE · ADMIN DASHBOARD",
        badge="ADMIN",
    )

    try:
        with st.spinner("Loading governance telemetry from FastAPI..."):
            sources = client.list_sources()
            scans = client.list_scans(limit=20)
            policies = client.list_policies()
            audits = client.list_audit_events(limit=100)

            latest_completed = next((s for s in scans if s.get("status") == "COMPLETED"), None)
            latest_scan_detail = (
                client.get_scan(int(latest_completed["id"]))
                if latest_completed is not None
                else None
            )
    except APIError as exc:
        st.error(f"Failed to load governance dashboard ({exc.status_code}): {exc.detail}")
        return

    enabled_sources = sum(1 for s in sources if s.get("enabled"))
    enabled_policies = [p for p in policies if p.get("enabled")]

    classifications = latest_scan_detail.get("classifications", []) if latest_scan_detail else []
    sensitive_cols = sum(
        1
        for c in classifications
        if (c.get("approved_tag") or c.get("proposed_tag"))
        in {"PII_HIGH", "FINANCIAL_CONFIDENTIAL"}
    )
    pending_reviews = sum(1 for c in classifications if c.get("review_status") == "PENDING")

    allowed_cnt = sum(1 for a in audits if a.get("decision") == "ALLOWED")
    masked_cnt = sum(1 for a in audits if a.get("decision") == "MASKED")
    denied_cnt = sum(1 for a in audits if a.get("decision") == "DENIED")

    last_scan = scans[0] if scans else None
    last_scan_label = f"#{last_scan['id']} · {last_scan['status']}" if last_scan else "No scans"
    last_scan_delta = (
        str(last_scan["started_at"])[:19].replace("T", " ") + " UTC"
        if last_scan
        else "Run a scan in Data Sources"
    )

    # Row 1: Discovery & Policy Posture
    r1c1, r1c2, r1c3 = st.columns(3)
    with r1c1:
        render_kpi_card(
            "Connected Data Sources",
            f"{enabled_sources} / {len(sources)}",
            "Read-only target databases",
            tone="navy",
        )
    with r1c2:
        render_kpi_card(
            "Sensitive Columns Discovered",
            sensitive_cols,
            f"Out of {len(classifications)} scanned columns"
            if classifications
            else "No completed scan yet",
            tone="blue",
        )
    with r1c3:
        render_kpi_card(
            "Pending Classification Reviews",
            pending_reviews,
            "Default-DENY until approved" if pending_reviews else "All reviewed",
            tone="warning" if pending_reviews else "success",
        )

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    # Row 2: Enforcement & Scan Status
    r2c1, r2c2, r2c3 = st.columns(3)
    with r2c1:
        render_kpi_card(
            "Active Masking Policies",
            len(enabled_policies),
            f"{len(policies)} total configured rules",
            tone="teal",
        )
    with r2c2:
        render_kpi_card(
            "Access Activity (Recent 100)",
            f"{allowed_cnt}A · {masked_cnt}M · {denied_cnt}D",
            "Allowed · Masked · Denied",
            tone="danger" if denied_cnt else "success",
        )
    with r2c3:
        scan_tone = (
            "success"
            if last_scan and last_scan["status"] == "COMPLETED"
            else ("danger" if last_scan and last_scan["status"] == "FAILED" else "neutral")
        )
        render_kpi_card("Last Scan Status", last_scan_label, last_scan_delta, tone=scan_tone)

    # Quick Actions
    render_section_header("Quick Governance Actions")
    qa1, qa2, qa3, qa4 = st.columns(4)
    with qa1:
        with st.container(border=True):
            st.page_link(
                "views/2_Data_Sources.py",
                label="Scan Data Sources",
                icon=":material/database:",
                use_container_width=True,
            )
    with qa2:
        with st.container(border=True):
            st.page_link(
                "views/3_Discovery_Review.py",
                label=f"Review Classifications ({pending_reviews})",
                icon=":material/manage_search:",
                use_container_width=True,
            )
    with qa3:
        with st.container(border=True):
            st.page_link(
                "views/4_Role_Policies.py",
                label="Configure Policies",
                icon=":material/policy:",
                use_container_width=True,
            )
    with qa4:
        with st.container(border=True):
            st.page_link(
                "views/5_Policy_Simulator.py",
                label="Launch Simulator",
                icon=":material/science:",
                use_container_width=True,
            )

    # Charts Row
    render_section_header(
        "Governance Analytics",
        "Interactive breakdown of sensitivity tags, role policy coverage, and audit decisions.",
    )
    ch1, ch2, ch3 = st.columns(3, gap="medium")

    with ch1:
        with st.container(border=True):
            st.markdown("**Classification Distribution**")
            if classifications:
                st.altair_chart(
                    _chart_classification_distribution(classifications),
                    use_container_width=True,
                )
            else:
                render_empty_state(
                    "No Scan Data",
                    "Run a discovery scan to populate classification metrics.",
                )

    with ch2:
        with st.container(border=True):
            st.markdown("**Role-Policy Coverage**")
            if enabled_policies:
                st.altair_chart(
                    _chart_policy_coverage(policies),
                    use_container_width=True,
                )
            else:
                render_empty_state(
                    "No Active Policies",
                    "Add rules in Governance -> Role Policies.",
                )

    with ch3:
        with st.container(border=True):
            st.markdown("**Audit Activity Breakdown**")
            if audits:
                st.altair_chart(
                    _chart_audit_activity(audits),
                    use_container_width=True,
                )
            else:
                render_empty_state(
                    "No Audit Events",
                    "Events appear when queries or admin actions execute.",
                )

    # Recent Audit Activity Table
    with st.container(border=True):
        hdr_l, hdr_r = st.columns([3, 1], vertical_alignment="center")
        with hdr_l:
            st.markdown("**Recent Gateway & Admin Activity**")
        with hdr_r:
            st.markdown(
                f"<div style='text-align:right;'>{badge_html('LAST 10 EVENTS', 'neutral')}</div>",
                unsafe_allow_html=True,
            )

        if audits:
            formatted = [
                {
                    "Time (UTC)": str(a["timestamp"])[:19].replace("T", " "),
                    "Actor": a["actor"],
                    "Role(s)": a["roles_snapshot"],
                    "Source": a["source_name"],
                    "Decision": a["decision"],
                    "Rows": a["row_count"],
                    "Latency (ms)": a["duration_ms"],
                }
                for a in audits[:10]
            ]
            st.dataframe(
                pd.DataFrame(formatted),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Rows": st.column_config.NumberColumn("Rows", format="%d"),
                    "Latency (ms)": st.column_config.NumberColumn("Latency (ms)", format="%d ms"),
                },
            )
        else:
            render_empty_state(
                "No Audit Events Yet",
                "Audit records appear automatically when queries or admin changes occur.",
            )


main()
