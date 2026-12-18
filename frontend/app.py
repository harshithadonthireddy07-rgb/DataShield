"""DataShield Streamlit entrypoint — enterprise sign-in and role-grouped navigation."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pathlib import Path

import streamlit as st

from frontend.components.api_client import APIError, DataShieldClient
from frontend.components.auth_guard import LOGO_PATH, render_sidebar_session
from frontend.components.ui import render_kpi_card, render_page_header, render_section_header

PAGE_ICON = str(LOGO_PATH) if Path(LOGO_PATH).exists() else "🛡️"

st.set_page_config(
    page_title="DataShield — Enterprise Data Masking",
    page_icon=PAGE_ICON,
    layout="wide",
)


def _render_unauthenticated_home() -> None:
    """Render split-column enterprise banking sign-in experience."""
    render_page_header(
        title="DataShield Security Gateway",
        subtitle=(
            "Role-aware dynamic data masking gateway for banking databases. "
            "Protect PII and financial records at query time without altering source tables."
        ),
        breadcrumb="DATASHIELD · ENTERPRISE DATA SECURITY",
        badge="READ-ONLY GATEWAY",
    )

    left, right = st.columns([1.2, 1], gap="large")
    with left:
        with st.container(border=True):
            st.markdown("#### Security & Governance Architecture")
            st.markdown(
                """
                - **Zero Source Mutation:** Target databases are accessed exclusively via read-only
                  connections; original banking records remain untouched.
                - **Deterministic Discovery:** Bounded schema and sample scanning tags `PII_HIGH`
                  and `FINANCIAL_CONFIDENTIAL` columns with human-in-the-loop review.
                - **Deny-Wins RBAC & Inference Guard:** SQLGlot AST validation blocks writes,
                  `SELECT *`, and filtering or sorting on restricted columns.
                - **Fail-Closed Audit Trail:** Every allowed, masked, and denied query is logged
                  without exposing raw PII or secrets.
                """
            )

    with right:
        with st.container(border=True):
            col_logo, col_title = st.columns([0.22, 0.78], vertical_alignment="center")
            with col_logo:
                if Path(LOGO_PATH).exists():
                    st.image(str(LOGO_PATH), width=52)
            with col_title:
                st.markdown("#### Sign In to Workspace")
                st.caption("Argon2id + JWT · Server-side role resolution")

            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter username")
                password = st.text_input("Password", type="password", placeholder="Enter password")
                submitted = st.form_submit_button(
                    "Sign In", type="primary", use_container_width=True
                )

            if submitted:
                if not username.strip() or not password:
                    st.error("Please enter both username and password.")
                    return
                try:
                    client = DataShieldClient()
                    token_resp = client.login(username.strip(), password)
                    authed_client = DataShieldClient(token=token_resp["access_token"])
                    me_resp = authed_client.me()
                    st.session_state["access_token"] = token_resp["access_token"]
                    st.session_state["current_user"] = me_resp
                    st.rerun()
                except APIError as exc:
                    st.error(f"Sign-in failed ({exc.status_code}): {exc.detail}")


def home_page() -> None:
    """Render sign-in screen or role-tailored workspace launcher."""
    render_sidebar_session()
    user = st.session_state.get("current_user")
    if not user:
        _render_unauthenticated_home()
        return

    roles = user.get("roles", [])
    role_set = set(roles)
    primary_role = roles[0].upper() if roles else "USER"

    render_page_header(
        title=f"Welcome back, {user['username']}",
        subtitle="Select an authorized workspace module below or from the left navigation.",
        breadcrumb="DATASHIELD WORKSPACE",
        badge=primary_role,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        render_kpi_card(
            "Active Role(s)", ", ".join(roles) or "none", "Resolved server-side", tone="blue"
        )
    with c2:
        render_kpi_card("Security Boundary", "FastAPI Gateway", "Read-only target DB", tone="teal")
    with c3:
        scope_label = (
            "Full Governance & Audit"
            if "admin" in role_set
            else ("Audit & Compliance" if "auditor" in role_set else "Masked Query Workbench")
        )
        render_kpi_card("Authorized Scope", scope_label, "Backend RBAC enforced", tone="navy")

    render_section_header(
        "Authorized Modules",
        "Quick-launch cards tailored to your server-resolved role.",
    )

    if "admin" in role_set:
        q1, q2, q3, q4 = st.columns(4)
        with q1:
            with st.container(border=True):
                st.markdown("**Governance Overview**")
                st.caption("Posture KPIs, policy coverage, and audit activity.")
                st.page_link(
                    "views/1_Admin_Dashboard.py", label="Open Overview", icon=":material/dashboard:"
                )
        with q2:
            with st.container(border=True):
                st.markdown("**Discovery Review**")
                st.caption("Approve or override proposed PII & financial tags.")
                st.page_link(
                    "views/3_Discovery_Review.py",
                    label="Open Review",
                    icon=":material/manage_search:",
                )
        with q3:
            with st.container(border=True):
                st.markdown("**Policy Simulator**")
                st.caption("Compare Support vs. Analyst masking side by side.")
                st.page_link(
                    "views/5_Policy_Simulator.py", label="Open Simulator", icon=":material/science:"
                )
        with q4:
            with st.container(border=True):
                st.markdown("**Query Workbench**")
                st.caption("Execute validated queries with live masking.")
                st.page_link(
                    "views/6_Query_Workbench.py", label="Open Workbench", icon=":material/terminal:"
                )
    elif role_set.intersection({"support", "analyst"}):
        with st.container(border=True):
            st.markdown("**Query Workbench**")
            st.caption(
                "Run pre-approved templates or build constrained queries. "
                "Results are dynamically masked for your role."
            )
            st.page_link(
                "views/6_Query_Workbench.py",
                label="Open Query Workbench",
                icon=":material/terminal:",
            )
    elif "auditor" in role_set:
        with st.container(border=True):
            st.markdown("**Audit Explorer**")
            st.caption(
                "Inspect allowed, masked, and denied access events without raw PII exposure."
            )
            st.page_link(
                "views/7_Audit_Explorer.py",
                label="Open Audit Explorer",
                icon=":material/receipt_long:",
            )


def build_navigation_pages(roles: list[str]) -> dict[str, list] | list:
    """Return grouped Streamlit pages authorized for the authenticated user's roles."""
    home = st.Page(home_page, title="Home", icon=":material/home:", default=True)
    role_set = set(roles)

    if not role_set:
        return [home]

    nav_groups: dict[str, list] = {"Workspace": [home]}

    if "admin" in role_set:
        nav_groups["Governance"] = [
            st.Page(
                "views/1_Admin_Dashboard.py",
                title="Overview",
                icon=":material/dashboard:",
            ),
            st.Page(
                "views/2_Data_Sources.py",
                title="Data Sources",
                icon=":material/database:",
            ),
            st.Page(
                "views/3_Discovery_Review.py",
                title="Discovery Review",
                icon=":material/manage_search:",
            ),
            st.Page(
                "views/4_Role_Policies.py",
                title="Role Policies",
                icon=":material/policy:",
            ),
            st.Page(
                "views/5_Policy_Simulator.py",
                title="Policy Simulator",
                icon=":material/science:",
            ),
        ]

    ops_pages: list = []
    if role_set.intersection({"admin", "support", "analyst"}):
        ops_pages.append(
            st.Page(
                "views/6_Query_Workbench.py",
                title="Query Workbench",
                icon=":material/terminal:",
            )
        )
    if role_set.intersection({"admin", "auditor"}):
        ops_pages.append(
            st.Page(
                "views/7_Audit_Explorer.py",
                title="Audit Explorer",
                icon=":material/receipt_long:",
            )
        )
    if ops_pages:
        nav_groups["Operations & Compliance"] = ops_pages

    return nav_groups


def main() -> None:
    """Configure role-filtered navigation and execute the selected page."""
    user = st.session_state.get("current_user")
    roles = user.get("roles", []) if user else []
    nav = st.navigation(build_navigation_pages(roles))
    nav.run()


if __name__ == "__main__":
    main()
