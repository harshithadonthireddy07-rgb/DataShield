"""DataShield Streamlit entrypoint — enterprise sign-in and role-grouped navigation."""

import streamlit as st

from frontend.components.api_client import APIError, DataShieldClient
from frontend.components.auth_guard import render_sidebar_session
from frontend.components.ui import render_kpi_card, render_page_header

st.set_page_config(
    page_title="DataShield — Enterprise Data Masking",
    page_icon="🛡️",
    layout="wide",
)


def _render_unauthenticated_home() -> None:
    """Render split-column enterprise sign-in experience."""
    render_page_header(
        title="DataShield",
        subtitle=(
            "Role-aware dynamic data masking gateway for banking databases. "
            "Protect PII and financial records at query time without altering source tables."
        ),
        breadcrumb="ZENITH 2K26 · BFSI-01",
    )

    left, right = st.columns([1.15, 1], gap="large")
    with left:
        with st.container(border=True):
            st.markdown("#### Security & Governance Architecture")
            st.markdown(
                """
                - **Zero Source Mutation:** Target databases are accessed exclusively via read-only
                  connections; original bank records remain untouched.
                - **Deterministic Discovery:** Bounded schema and sample scanning tags `PII_HIGH`
                  and `FINANCIAL_CONFIDENTIAL` columns with human-in-the-loop review.
                - **Deny-Wins RBAC & Inference Guard:** SQLGlot AST validation blocks writes,
                  `SELECT *`, and filtering/sorting on restricted columns.
                - **Fail-Closed Audit Trail:** Every allowed, masked, and denied query is logged
                  without exposing raw PII or secrets.
                """
            )

    with right:
        with st.container(border=True):
            st.markdown("#### Sign In to Workspace")
            st.caption(
                "Credentials are verified via Argon2id + JWT. Roles are resolved server-side."
            )
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="e.g., admin_demo")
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

            with st.expander("Pre-Saved Demo Accounts (Evaluator Quick Reference)"):
                st.markdown(
                    """
                    | Role | Username | Password |
                    | :--- | :--- | :--- |
                    | **Admin** | `admin_demo` | `Admin@123` |
                    | **Support** | `support_demo` | `Support@123` |
                    | **Analyst** | `analyst_demo` | `Analyst@123` |
                    | **Auditor** | `auditor_demo` | `Auditor@123` |
                    """
                )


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
        subtitle="Select a workspace module from the left navigation to begin.",
        breadcrumb="DATASHIELD WORKSPACE",
        badge=primary_role,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        render_kpi_card("Active Role(s)", ", ".join(roles) or "none", "Resolved server-side")
    with c2:
        render_kpi_card("Security Boundary", "FastAPI Gateway", "Read-only target DB")
    with c3:
        scope_label = (
            "Full Governance & Audit"
            if "admin" in role_set
            else ("Audit & Compliance" if "auditor" in role_set else "Masked Query Workbench")
        )
        render_kpi_card("Authorized Scope", scope_label, "Backend RBAC enforced")

    st.markdown("### Available Modules for Your Role")
    if "admin" in role_set:
        st.info(
            "**Governance Flow:** Use **Data Sources** to test/scan target databases -> "
            "**Discovery Review** to approve sensitivity tags -> **Role Policies** & "
            "**Policy Simulator** to configure and preview masking."
        )
    elif role_set.intersection({"support", "analyst"}):
        st.info(
            "**Query Workbench:** Open **Query Workbench** in the sidebar to run pre-approved "
            "templates or build constrained queries. Results are dynamically masked for your role."
        )
    elif "auditor" in role_set:
        st.info(
            "**Compliance Oversight:** Open **Audit Explorer** in the sidebar to inspect allowed, "
            "masked, and denied access events without raw PII exposure."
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
