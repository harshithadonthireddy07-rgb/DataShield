"""Audit Explorer page — read-only inspection of access and admin events (no raw PII)."""

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page


def main() -> None:
    client = require_authenticated_page("admin", "auditor")
    st.title("📜 Audit Explorer")
    st.caption("Read-only compliance audit trail. Raw PII and secrets are never logged.")

    c1, c2, c3, c4 = st.columns(4)
    actor = c1.text_input("Filter by Actor (optional)")
    decision = c2.selectbox(
        "Decision",
        [
            "ALL",
            "ALLOWED",
            "MASKED",
            "DENIED",
            "ADMIN_CLASSIFICATION_CHANGE",
            "ADMIN_POLICY_CHANGE",
        ],
    )
    source_name = c3.text_input("Source Name (optional)")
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
        st.info("No matching audit events found.")
        return

    st.metric("Matching Audit Events", len(events))
    st.dataframe(pd.DataFrame(events), use_container_width=True, hide_index=True)


main()
