"""Role Policies page — guided role-based masking policy management (no raw JSON)."""

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page
from frontend.components.ui import render_empty_state, render_page_header, render_section_header


def _build_guided_params(method: str) -> dict:
    """Render structured parameter inputs based on the selected masking method."""
    if method == "PARTIAL_MASK":
        mask_type = st.selectbox(
            "Partial Mask Format",
            ["phone", "card", "email", "text"],
            help=(
                "phone: 98XXXXXX10 | card: 4111-XXXX-XXXX-1111 | "
                "email: a***@domain | text: inline free-text PII"
            ),
        )
        return {"type": mask_type}
    if method == "NUMERIC_BUCKET":
        step = st.number_input(
            "Bucket Step Size",
            min_value=100,
            max_value=1000000,
            value=10000,
            step=1000,
        )
        return {"step": int(step)}
    if method == "NUMERIC_ROUND":
        nearest = st.number_input(
            "Round to Nearest",
            min_value=1,
            max_value=1000000,
            value=1000,
            step=100,
        )
        return {"nearest": int(nearest)}
    return {}


def main() -> None:
    client = require_authenticated_page("admin")
    render_page_header(
        title="Role-Based Masking Policies",
        subtitle=(
            "Configure how sensitive tags and columns are protected per role. "
            "Precedence: Column > Tag · Multi-role & tie-break: Deny-wins."
        ),
        breadcrumb="GOVERNANCE · ROLE POLICIES",
        badge="ADMIN",
    )

    tabs = st.tabs(["All Roles", "support", "analyst", "auditor", "admin"])
    role_filters = [None, "support", "analyst", "auditor", "admin"]

    for tab, role_filter in zip(tabs, role_filters, strict=True):
        with tab:
            try:
                policies = client.list_policies(role_name=role_filter)
            except APIError as exc:
                st.error(f"Failed to load policies ({exc.status_code}): {exc.detail}")
                continue

            if policies:
                display = [
                    {
                        "ID": p["id"],
                        "Role": p["role_name"],
                        "Target Type": p["target_type"],
                        "Target": p["target_value"],
                        "Action": p["action"],
                        "Method": p["method"] or "—",
                        "Params": p["params_json"],
                        "Priority": p["priority"],
                        "Enabled": p["enabled"],
                    }
                    for p in policies
                ]
                st.dataframe(
                    pd.DataFrame(display),
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Priority": st.column_config.NumberColumn("Priority", format="%d"),
                    },
                )
            else:
                render_empty_state(
                    "No Policies Configured",
                    "Use the Guided Policy Builder below to add a masking rule.",
                )

    render_section_header(
        "Guided Policy Builder",
        "Create or update a tag-level or column-level rule without editing raw JSON.",
    )
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        role_name = c1.selectbox("Role", ["support", "analyst", "auditor", "admin"])
        target_type = c2.selectbox("Target Type", ["TAG", "COLUMN"])
        if target_type == "TAG":
            target_value = c3.selectbox(
                "Sensitivity Tag", ["PII_HIGH", "FINANCIAL_CONFIDENTIAL", "PUBLIC"]
            )
        else:
            target_value = c3.text_input(
                "Target Column (table.column)", placeholder="e.g., customers.mob_no"
            )

        c4, c5, c6 = st.columns(3)
        action = c4.selectbox("Action", ["MASK", "ALLOW", "DENY"])
        method: str | None = None
        params: dict = {}
        if action == "MASK":
            method = c5.selectbox(
                "Masking Method",
                ["REDACT", "PARTIAL_MASK", "HMAC_PSEUDONYM", "NUMERIC_BUCKET", "NUMERIC_ROUND"],
            )
            with c6:
                params = _build_guided_params(method)
        else:
            c5.caption("No masking method needed for ALLOW or DENY.")

        priority = st.number_input(
            "Priority (lower number = higher priority)", min_value=1, max_value=1000, value=100
        )

        if st.button("Verify & Activate Policy", type="primary"):
            if not target_value.strip():
                st.error("Target Column is required when Target Type is COLUMN.")
                return
            payload = {
                "role_name": role_name,
                "target_type": target_type,
                "target_value": target_value.strip(),
                "action": action,
                "method": method,
                "params": params,
                "priority": int(priority),
                "enabled": True,
            }
            try:
                verification = client.verify_policy(payload)
            except APIError as exc:
                st.error(f"Verification failed ({exc.status_code}): {exc.detail}")
                return

            for chk in verification.get("checks", []):
                if chk["status"] == "PASS":
                    st.success(f"**{chk['name']}**: {chk['detail']}")
                elif chk["status"] == "WARN":
                    st.warning(f"**{chk['name']}**: {chk['detail']}")
                else:
                    st.error(f"**{chk['name']}**: {chk['detail']}")

            preview = verification.get("preview") or {}
            if preview:
                st.caption(
                    f"Synthetic preview ({preview.get('sample_type', 'sample')}): "
                    f"`{preview.get('masked_output')}`"
                )

            if not verification.get("passed"):
                st.error("Activation blocked: resolve failing security checks above.")
                return

            try:
                saved = client.upsert_policy(payload)
                st.success(
                    f"Verified & activated policy #{saved['id']}: {saved['role_name']} -> "
                    f"{saved['target_value']} ({saved['action']})"
                )
                st.rerun()
            except APIError as exc:
                st.error(f"Failed to save policy ({exc.status_code}): {exc.detail}")


main()
