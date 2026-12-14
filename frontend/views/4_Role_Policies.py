"""Role Policies page — configure role-based masking policies per tag or column."""

import json

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page


def main() -> None:
    client = require_authenticated_page("admin")
    st.title("🛡️ Role-Based Masking Policies")
    st.caption("Precedence: Column > Tag | Equal specificity & Multi-role: Deny-wins.")

    role_filter = st.selectbox("Filter by Role", ["ALL", "support", "analyst", "auditor", "admin"])
    try:
        policies = client.list_policies(
            role_name=None if role_filter == "ALL" else role_filter
        )
    except APIError as exc:
        st.error(f"Failed to load policies ({exc.status_code}): {exc.detail}")
        return

    if policies:
        st.dataframe(pd.DataFrame(policies), use_container_width=True, hide_index=True)
    else:
        st.info("No policies configured for this filter yet.")

    st.subheader("Create or Update Policy")
    with st.form("policy_form"):
        c1, c2, c3 = st.columns(3)
        role_name = c1.selectbox("Role", ["support", "analyst", "auditor", "admin"])
        target_type = c2.selectbox("Target Type", ["TAG", "COLUMN"])
        target_value = c3.text_input("Target Value (e.g., PII_HIGH or customers.mob_no)")

        c4, c5, c6 = st.columns(3)
        action = c4.selectbox("Action", ["MASK", "ALLOW", "DENY"])
        method = c5.selectbox(
            "Masking Method (when Action=MASK)",
            ["REDACT", "PARTIAL_MASK", "HMAC_PSEUDONYM", "NUMERIC_BUCKET", "NUMERIC_ROUND"],
        )
        priority = c6.number_input(
            "Priority (lower = higher)", min_value=1, max_value=1000, value=100
        )

        params_raw = st.text_input(
            "Params JSON (e.g., {\"type\": \"phone\"} or {\"step\": 10000})",
            value="{}",
        )
        submitted = st.form_submit_button("Save Policy", type="primary")

    if submitted:
        if not target_value.strip():
            st.error("Target Value is required.")
            return
        try:
            params = json.loads(params_raw)
        except json.JSONDecodeError:
            st.error("Params must be valid JSON.")
            return

        payload = {
            "role_name": role_name,
            "target_type": target_type,
            "target_value": target_value.strip(),
            "action": action,
            "method": method if action == "MASK" else None,
            "params": params,
            "priority": int(priority),
            "enabled": True,
        }
        try:
            saved = client.upsert_policy(payload)
            st.success(
                f"Saved policy #{saved['id']} for {saved['role_name']} -> "
                f"{saved['target_value']} ({saved['action']})"
            )
            st.rerun()
        except APIError as exc:
            st.error(f"Failed to save policy ({exc.status_code}): {exc.detail}")


main()
