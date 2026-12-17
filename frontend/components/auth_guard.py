"""Shared Streamlit session, theme injection, and role-display guard helpers."""

import html

import streamlit as st

from frontend.components.api_client import DataShieldClient
from frontend.components.ui import badge_html
from frontend.styles.theme import inject_theme


def get_client() -> DataShieldClient:
    """Return a DataShieldClient bound to the current session's JWT (if any)."""
    token = st.session_state.get("access_token")
    return DataShieldClient(token=token)


def render_sidebar_session() -> None:
    """Inject global theme and render authenticated user session card in sidebar."""
    inject_theme()
    user = st.session_state.get("current_user")
    with st.sidebar:
        st.markdown(
            """
            <div style="margin-bottom: 0.75rem;">
                <div style="font-size: 1.15rem; font-weight: 700; color: #0F172A;">
                    DataShield
                </div>
                <div style="font-size: 0.75rem; color: #64748B;">
                    Dynamic Data Masking Gateway
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if user:
            roles = user.get("roles", [])
            badges = " ".join(badge_html(r.upper(), "info") for r in roles) or badge_html("NONE")
            safe_user = html.escape(str(user["username"]))
            st.markdown(
                f"""
                <div class="ds-session-card">
                    <div class="ds-session-user">{safe_user}</div>
                    <div class="ds-session-meta">Server-resolved role</div>
                    <div style="margin-top: 0.4rem;">{badges}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Sign Out", use_container_width=True):
                st.session_state.pop("access_token", None)
                st.session_state.pop("current_user", None)
                st.rerun()
        else:
            st.caption("Sign in to access your authorized workspace.")


def require_authenticated_page(*allowed_roles: str) -> DataShieldClient:
    """Ensure the user is signed in (and optionally holds an expected UI role)."""
    render_sidebar_session()
    user = st.session_state.get("current_user")
    token = st.session_state.get("access_token")
    if not user or not token:
        st.warning("Session expired or not signed in. Please sign in on the Home page.")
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
