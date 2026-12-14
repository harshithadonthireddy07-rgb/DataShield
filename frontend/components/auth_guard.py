"""Shared Streamlit session and role-display guard helpers."""

import streamlit as st

from frontend.components.api_client import DataShieldClient


def get_client() -> DataShieldClient:
    """Return a DataShieldClient bound to the current session's JWT (if any)."""
    token = st.session_state.get("access_token")
    return DataShieldClient(token=token)


def render_sidebar_session() -> None:
    """Render authenticated user info and logout button in the Streamlit sidebar."""
    user = st.session_state.get("current_user")
    with st.sidebar:
        st.markdown("### DataShield Session")
        if user:
            roles_str = ", ".join(user.get("roles", [])) or "none"
            st.success(f"Signed in as **{user['username']}**")
            st.caption(f"Server-resolved roles: `{roles_str}`")
            if st.button("Sign Out", use_container_width=True):
                st.session_state.pop("access_token", None)
                st.session_state.pop("current_user", None)
                st.rerun()
        else:
            st.info("Not signed in. Use the Home page to authenticate.")


def require_authenticated_page(*allowed_roles: str) -> DataShieldClient:
    """Ensure the user is signed in (and optionally holds an expected UI role)."""
    render_sidebar_session()
    user = st.session_state.get("current_user")
    token = st.session_state.get("access_token")
    if not user or not token:
        st.warning("Please sign in on the main **Home** page first.")
        st.stop()

    if allowed_roles:
        user_roles = set(user.get("roles", []))
        if not user_roles.intersection(allowed_roles):
            st.error(
                f"Access restricted. Required role(s): {', '.join(allowed_roles)}. "
                f"Your roles: {', '.join(sorted(user_roles)) or 'none'}."
            )
            st.stop()

    return get_client()
