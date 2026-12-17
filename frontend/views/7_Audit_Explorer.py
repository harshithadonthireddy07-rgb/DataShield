"""Audit Explorer page — read-only compliance inspection (zero raw PII)."""

import json

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page
from frontend.components.ui import render_empty_state, render_kpi_card, render_page_header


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
        actor = c1.text_input("Actor", placeholder="e.g., support_demo")
        decision = c2.selectbox(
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
        source_name = c3.text_input("Source Name", placeholder="e.g., saffron_bank_sqlite")
        limit = c4.number_input("Max Rows", min_value=10, max_value=500, value=100, step=10)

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
        render_kpi_card("Matching Events", len(events))
    with k2:
        render_kpi_card("Allowed", allowed_cnt)
    with k3:
        render_kpi_card("Masked", masked_cnt)
    with k4:
        render_kpi_card("Denied / Blocked", denied_cnt)

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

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
    st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

    with st.expander("Inspect Event Details"):
        ev_map = {
            f"#{e['id']} · {e['actor']} · {e['decision']} ({str(e['timestamp'])[:19]})": e
            for e in events
        }
        selected_ev = ev_map[st.selectbox("Select Event", list(ev_map.keys()))]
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
