"""Audit Explorer — compliance trail with date/actor/role/decision filters (zero raw PII)."""

import html
import json
from datetime import datetime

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


def _chart_audit_timeline(events: list[dict]) -> alt.Chart:
    """Build an Altair stacked bar chart of audit decisions by UTC date."""
    rows = []
    for ev in events:
        ts_str = str(ev.get("timestamp", ""))[:10]
        rows.append({"Date": ts_str, "Decision": ev.get("decision", "UNKNOWN")})
    df = pd.DataFrame(rows)
    agg = df.groupby(["Date", "Decision"], as_index=False).size().rename(columns={"size": "Events"})
    color_scale = alt.Scale(
        domain=["ALLOWED", "MASKED", "DENIED"],
        range=["#059669", "#D97706", "#DC2626"],
    )
    return (
        alt.Chart(agg)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("Date:N", title="UTC Date", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Events:Q", title="Events"),
            color=alt.Color("Decision:N", scale=color_scale, legend=alt.Legend(orient="bottom")),
            tooltip=["Date:N", "Decision:N", "Events:Q"],
        )
        .properties(height=200)
    )


def main() -> None:
    client = require_authenticated_page("admin", "auditor")
    user = st.session_state.get("current_user", {})
    roles = user.get("roles", [])
    badge = "ADMIN" if "admin" in roles else "AUDITOR"

    render_page_header(
        title="Audit Explorer",
        subtitle=(
            "Read-only compliance trail of allowed, masked, and denied queries plus admin changes. "
            "Raw PII and secrets are never logged."
        ),
        breadcrumb="COMPLIANCE · AUDIT EXPLORER",
        badge=badge,
    )

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4)
        actor = c1.text_input("Actor", placeholder="Filter by username")
        role_filter = c2.selectbox("Role Filter", ["ALL", "support", "analyst", "auditor", "admin"])
        decision = c3.selectbox(
            "Decision",
            [
                "ALL",
                "ALLOWED",
                "MASKED",
                "DENIED",
                "ADMIN_CLASSIFICATION_CHANGE",
                "ADMIN_POLICY_CHANGE",
                "ADMIN_DISCOVERY_SCAN",
                "ADMIN_POLICY_SIMULATION",
            ],
        )
        source_name = c4.text_input("Source Name", placeholder="e.g., saffron_bank_sqlite")

        d1, d2, d3 = st.columns([1.2, 1.2, 1])
        use_date_filter = d1.checkbox("Filter by UTC Date Range", value=False)
        start_date = d2.date_input("From Date (UTC)", disabled=not use_date_filter)
        end_date = d3.date_input("To Date (UTC)", disabled=not use_date_filter)
        limit = st.slider("Max Events to Fetch", min_value=25, max_value=500, value=150, step=25)

    try:
        events = client.list_audit_events(
            actor=actor.strip() or None,
            decision=None if decision == "ALL" else decision,
            source_name=source_name.strip() or None,
            limit=int(limit),
        )
    except APIError as exc:
        st.error(f"Failed to load audit events ({exc.status_code}): {exc.detail}")
        return

    if role_filter != "ALL":
        events = [
            e for e in events if role_filter.lower() in str(e.get("roles_snapshot", "")).lower()
        ]

    if use_date_filter:
        filtered_by_date = []
        for e in events:
            try:
                ev_date = datetime.fromisoformat(str(e["timestamp"]).replace("Z", "+00:00")).date()
            except ValueError:
                continue
            if start_date <= ev_date <= end_date:
                filtered_by_date.append(e)
        events = filtered_by_date

    if not events:
        render_empty_state(
            "No Matching Audit Events",
            "Adjust your filters or run queries/admin actions to generate audit records.",
        )
        return

    allowed_cnt = sum(1 for e in events if e["decision"] == "ALLOWED")
    masked_cnt = sum(1 for e in events if e["decision"] == "MASKED")
    denied_cnt = sum(1 for e in events if e["decision"] == "DENIED")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Matching Events", len(events), "Filtered audit records", tone="navy")
    with k2:
        render_kpi_card("Allowed", allowed_cnt, "Unmasked permitted", tone="success")
    with k3:
        render_kpi_card("Masked", masked_cnt, "Protected at gateway", tone="warning")
    with k4:
        render_kpi_card("Denied / Blocked", denied_cnt, "Policy or SQL guard", tone="danger")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown("**Audit Decision Activity**")
        st.altair_chart(_chart_audit_timeline(events), use_container_width=True)

    render_section_header("Audit Event Log")
    table_rows = [
        {
            "ID": e["id"],
            "Time (UTC)": str(e["timestamp"])[:19].replace("T", " "),
            "Actor": e["actor"],
            "Roles": e["roles_snapshot"],
            "Source": e["source_name"],
            "Decision": e["decision"],
            "Rows": e["row_count"],
            "Latency (ms)": e["duration_ms"],
            "Query Fingerprint": f"{e['query_fingerprint'][:16]}...",
        }
        for e in events
    ]
    st.dataframe(
        pd.DataFrame(table_rows),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Rows": st.column_config.NumberColumn("Rows", format="%d"),
            "Latency (ms)": st.column_config.NumberColumn("Latency (ms)", format="%d ms"),
        },
    )

    with st.container(border=True):
        st.markdown("#### Inspect Event Details")
        ev_map = {
            f"#{e['id']} · {e['actor']} · {e['decision']} ({str(e['timestamp'])[:19]})": e
            for e in events
        }
        selected_ev = ev_map[st.selectbox("Select Audit Event", list(ev_map.keys()))]
        st.markdown(
            f"Decision: {badge_html(selected_ev['decision'])} &nbsp; "
            f"Actor: <code>{html.escape(selected_ev['actor'])}</code> &nbsp; "
            f"Roles: <code>{html.escape(selected_ev['roles_snapshot'])}</code>",
            unsafe_allow_html=True,
        )
        d1, d2 = st.columns(2)
        with d1:
            st.markdown("**Tables & Columns Referenced**")
            try:
                st.json(json.loads(selected_ev["tables_columns_json"]))
            except json.JSONDecodeError:
                st.code(selected_ev["tables_columns_json"])
        with d2:
            st.markdown("**Masking / Policy Actions Applied**")
            try:
                st.json(json.loads(selected_ev["masking_actions_json"]))
            except json.JSONDecodeError:
                st.code(selected_ev["masking_actions_json"])
        st.caption(f"Full SHA-256 Query Fingerprint: `{selected_ev['query_fingerprint']}`")


main()
