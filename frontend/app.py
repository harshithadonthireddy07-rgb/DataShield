"""DataShield Streamlit entrypoint — authentication and role-filtered navigation."""

import streamlit as st

from frontend.components.api_client import APIError, DataShieldClient
from frontend.components.auth_guard import render_sidebar_session

st.set_page_config(
    page_title="DataShield — Smart Data Masking",
    page_icon="🛡️",
    layout="wide",
)


def home_page() -> None:
    """Render login screen or authenticated workspace summary."""
    render_sidebar_session()
    st.title("🛡️ DataShield — Role-Aware Dynamic Data Masking")
    st.caption("ZENITH 2K26 | BFSI-01 | Backend-Enforced PII & Financial Data Protection")

    user = st.session_state.get("current_user")
    if not user:
        st.subheader("Sign In (Pre-Saved Demo Accounts)")
        st.info(
            "Authentication is verified by the FastAPI backend (Argon2id + JWT). "
            "Roles are always resolved server-side."
        )
        with st.form("login_form"):
            username = st.text_input("Username (e.g., admin_demo, support_demo, analyst_demo)")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", use_container_width=True)

        if submitted:
            if not username or not password:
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
        return

    roles = user.get("roles", [])
    st.success(f"Welcome, **{user['username']}**! Active roles: `{', '.join(roles)}`")
    st.write("Use the sidebar to open the pages authorized for your role.")


def build_navigation_pages(roles: list[str]) -> list:
    """Return only the Streamlit pages appropriate for the authenticated user's roles."""
    pages = [st.Page(home_page, title="Home / Sign In", icon="🏠", default=True)]
    role_set = set(roles)

    if "admin" in role_set:
        pages.extend(
            [
                st.Page("views/1_Admin_Dashboard.py", title="Admin Dashboard", icon="📊"),
                st.Page("views/2_Data_Sources.py", title="Data Sources", icon="🗄️"),
                st.Page("views/3_Discovery_Review.py", title="Discovery Review", icon="🔍"),
                st.Page("views/4_Role_Policies.py", title="Role Policies", icon="🛡️"),
                st.Page("views/5_Policy_Simulator.py", title="Policy Simulator", icon="🧪"),
            ]
        )

    if role_set.intersection({"admin", "support", "analyst"}):
        pages.append(st.Page("views/6_Query_Workbench.py", title="Query Workbench", icon="💼"))

    if role_set.intersection({"admin", "auditor"}):
        pages.append(st.Page("views/7_Audit_Explorer.py", title="Audit Explorer", icon="📜"))

    return pages


def main() -> None:
    """Configure role-filtered navigation and execute the selected page."""
    user = st.session_state.get("current_user")
    roles = user.get("roles", []) if user else []
    nav = st.navigation(build_navigation_pages(roles))
    nav.run()


if __name__ == "__main__":
    main()
