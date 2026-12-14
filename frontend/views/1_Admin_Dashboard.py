"""Admin Dashboard page — overview of sources, scans, policies, and recent audits."""

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page


def main() -> None:
    client = require_authenticated_page("admin")
    st.title("📊 Admin Dashboard")

    try:
        sources = client.list_sources()
        policies = client.list_policies()
        audits = client.list_audit_events(limit=10)
    except APIError as exc:
        st.error(f"Failed to load dashboard data ({exc.status_code}): {exc.detail}")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Configured Data Sources", len(sources))
    c2.metric("Active / Saved Policies", len(policies))
    c3.metric("Recent Audit Events", len(audits))

    st.subheader("Recent Audit Activity")
    if audits:
        st.dataframe(pd.DataFrame(audits), use_container_width=True, hide_index=True)
    else:
        st.info("No audit events recorded yet.")


main()
