"""DataShield Streamlit entrypoint — enterprise sign-in and role-grouped navigation."""
import base64
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

import frontend.styles.theme as _theme_mod
from frontend.components.api_client import APIError, DataShieldClient
from frontend.components.auth_guard import LOGO_PATH, render_sidebar_session
from frontend.components.ui import render_kpi_card, render_page_header, render_section_header

if not hasattr(_theme_mod, "inject_login_theme"):
    importlib.reload(_theme_mod)
inject_login_theme = _theme_mod.inject_login_theme

PAGE_ICON = str(LOGO_PATH) if Path(LOGO_PATH).exists() else "🛡️"

st.set_page_config(
    page_title="DataShield — Enterprise Data Masking",
    page_icon=PAGE_ICON,
    layout="wide",
)


def _logo_data_uri() -> str:
    """Return a base64 data URI for the existing DataShield logo if available."""
    if Path(LOGO_PATH).exists():
        encoded = base64.b64encode(Path(LOGO_PATH).read_bytes()).decode("ascii")
        return f"data:image/png;base64,{encoded}"
    return ""


def _render_unauthenticated_home() -> None:
    """Render split-screen enterprise banking sign-in experience."""
    inject_login_theme()
    logo_uri = _logo_data_uri()
    logo_markup = (
        f'<img src="{logo_uri}" alt="DataShield logo" />'
        if logo_uri
        else (
            '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" '
            'stroke="#0F766E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
        )
    )

    with st.container(key="ds_login_page"):
        left_col, right_col = st.columns([55, 45], gap=None)

        with left_col:
            with st.container(key="ds_login_left"):
                st.markdown(
                    f"""
                    <svg class="ds-login-bg-curves" viewBox="0 0 800 900"
                        preserveAspectRatio="none" aria-hidden="true">
                        <defs>
                            <linearGradient id="dsCurveGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                                <stop offset="0%" stop-color="#2DD4BF" stop-opacity="0.16"/>
                                <stop offset="100%" stop-color="#0F766E" stop-opacity="0.02"/>
                            </linearGradient>
                        </defs>
                        <path d="M-40 620 C 180 520, 420 740, 820 560"
                            fill="none" stroke="url(#dsCurveGrad)" stroke-width="1.5"/>
                        <path d="M-40 690 C 210 590, 460 800, 820 630"
                            fill="none" stroke="url(#dsCurveGrad)" stroke-width="1.2"/>
                        <path d="M-40 760 C 250 670, 500 860, 820 710"
                            fill="none" stroke="url(#dsCurveGrad)" stroke-width="1"/>
                        <circle cx="620" cy="140" r="180" fill="url(#dsCurveGrad)" opacity="0.22"/>
                    </svg>
                    <div class="ds-login-left-inner">
                        <div>
                            <div class="ds-login-brand">
                                <div class="ds-login-logo-wrap">{logo_markup}</div>
                                <span class="ds-login-brand-name">DataShield</span>
                            </div>
                            <h1 class="ds-login-headline">
                                <span class="ds-headline-white">Protect sensitive data.</span>
                                <span class="ds-headline-teal">Enable trusted access.</span>
                            </h1>
                            <p class="ds-login-sub">
                                One secure gateway. Role-aware data visibility.
                            </p>
                            <div class="ds-feature-list">
                                <div class="ds-feature-item">
                                    <span class="ds-feature-icon" aria-hidden="true">
                                        <svg width="17" height="17" viewBox="0 0 24 24" fill="none"
                                            stroke="currentColor" stroke-width="2"
                                            stroke-linecap="round" stroke-linejoin="round">
                                            <circle cx="11" cy="11" r="7"/>
                                            <line x1="21" y1="21" x2="16.65" y2="16.65"/>
                                        </svg>
                                    </span>
                                    <span>Intelligent data discovery</span>
                                </div>
                                <div class="ds-feature-item">
                                    <span class="ds-feature-icon" aria-hidden="true">
                                        <svg width="17" height="17" viewBox="0 0 24 24" fill="none"
                                            stroke="currentColor" stroke-width="2"
                                            stroke-linecap="round" stroke-linejoin="round">
                                            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                                            <path d="m9 12 2 2 4-4"/>
                                        </svg>
                                    </span>
                                    <span>Dynamic data protection</span>
                                </div>
                                <div class="ds-feature-item">
                                    <span class="ds-feature-icon" aria-hidden="true">
                                        <svg width="17" height="17" viewBox="0 0 24 24" fill="none"
                                            stroke="currentColor" stroke-width="2"
                                            stroke-linecap="round" stroke-linejoin="round">
                                            <path d="M14 2H6a2 2 0 0 0-2 2v16
                                                a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                                            <polyline points="14 2 14 8 20 8"/>
                                            <line x1="8" y1="13" x2="16" y2="13"/>
                                            <line x1="8" y1="17" x2="13" y2="17"/>
                                        </svg>
                                    </span>
                                    <span>Auditable access</span>
                                </div>
                            </div>
                        </div>
                        <div class="ds-login-illustration" aria-hidden="true">
                            <svg viewBox="0 0 380 250" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <defs>
                                    <radialGradient id="dsGlow" cx="50%" cy="54%" r="50%">
                                        <stop offset="0%" stop-color="#2DD4BF"
                                            stop-opacity="0.34"/>
                                        <stop offset="55%" stop-color="#0EA5E9"
                                            stop-opacity="0.14"/>
                                        <stop offset="100%" stop-color="#102A43"
                                            stop-opacity="0"/>
                                    </radialGradient>
                                    <linearGradient id="dsDbBody" x1="0%" y1="0%" x2="100%" y2="0%">
                                        <stop offset="0%" stop-color="#0C4A6E"/>
                                        <stop offset="50%" stop-color="#0284C7"/>
                                        <stop offset="100%" stop-color="#0F766E"/>
                                    </linearGradient>
                                    <linearGradient id="dsDbTop"
                                        x1="0%" y1="0%" x2="100%" y2="100%">
                                        <stop offset="0%" stop-color="#67E8F9"/>
                                        <stop offset="100%" stop-color="#2DD4BF"/>
                                    </linearGradient>
                                    <linearGradient id="dsShieldGrad"
                                        x1="0%" y1="0%" x2="100%" y2="100%">
                                        <stop offset="0%" stop-color="#14B8A6"/>
                                        <stop offset="100%" stop-color="#0D9488"/>
                                    </linearGradient>
                                </defs>
                                <ellipse cx="185" cy="138" rx="170" ry="102" fill="url(#dsGlow)"/>
                                <ellipse cx="185" cy="156" rx="158" ry="52"
                                    stroke="#38BDF8" stroke-opacity="0.28" stroke-width="1.2"/>
                                <ellipse cx="185" cy="144" rx="126" ry="40" stroke="#2DD4BF"
                                    stroke-opacity="0.34" stroke-width="1" stroke-dasharray="4 4"/>
                                <circle cx="40" cy="138" r="3.2"
                                    fill="#2DD4BF" fill-opacity="0.78"/>
                                <circle cx="332" cy="132" r="3.2"
                                    fill="#38BDF8" fill-opacity="0.78"/>
                                <circle cx="96" cy="74" r="2.5" fill="#67E8F9" fill-opacity="0.7"/>
                                <circle cx="294" cy="82" r="2.8" fill="#2DD4BF" fill-opacity="0.7"/>
                                <!-- Database Stack -->
                                <path d="M118 152 V180 C118 190.5 146.2 199 181 199
                                    C215.8 199 244 190.5 244 180 V152 Z"
                                    fill="url(#dsDbBody)" stroke="#67E8F9"
                                    stroke-opacity="0.55" stroke-width="1.3"/>
                                <ellipse cx="181" cy="152" rx="63" ry="19.5" fill="#0E7490"
                                    stroke="#67E8F9" stroke-opacity="0.6" stroke-width="1.3"/>
                                <path d="M118 115 V143 C118 153.5 146.2 162 181 162
                                    C215.8 162 244 153.5 244 143 V115 Z"
                                    fill="url(#dsDbBody)" stroke="#67E8F9"
                                    stroke-opacity="0.68" stroke-width="1.3"/>
                                <ellipse cx="181" cy="115" rx="63" ry="19.5" fill="#0E7490"
                                    stroke="#67E8F9" stroke-opacity="0.72" stroke-width="1.3"/>
                                <path d="M118 78 V106 C118 116.5 146.2 125 181 125
                                    C215.8 125 244 116.5 244 106 V78 Z"
                                    fill="url(#dsDbBody)" stroke="#67E8F9"
                                    stroke-opacity="0.82" stroke-width="1.3"/>
                                <ellipse cx="181" cy="78" rx="63" ry="19.5"
                                    fill="url(#dsDbTop)" fill-opacity="0.88"
                                    stroke="#A5F3FC" stroke-width="1.5"/>
                                <!-- Security Shield with Checkmark -->
                                <path d="M250 108 L292 124 V157 C292 185 273.5 207.5 250 216
                                    C226.5 207.5 208 185 208 157 V124 L250 108 Z"
                                    fill="url(#dsShieldGrad)" stroke="#CCFBF1" stroke-width="2.2"/>
                                <path d="M235 158.5 L246 169.5 L267 146" stroke="#FFFFFF"
                                    stroke-width="4.5" stroke-linecap="round"
                                    stroke-linejoin="round"/>
                            </svg>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        with right_col:
            with st.container(key="ds_login_right"):
                with st.container(key="ds_login_card", border=True):
                    st.markdown(
                        """
                        <div class="ds-card-header">
                            <div class="ds-card-icon" aria-hidden="true">
                                <svg width="28" height="28" viewBox="0 0 24 24" fill="none"
                                    stroke="currentColor" stroke-width="1.8"
                                    stroke-linecap="round" stroke-linejoin="round">
                                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                                    <ellipse cx="12" cy="9.5" rx="3.5" ry="1.3"/>
                                    <path d="M8.5 9.5v4c0 .7 1.6 1.3 3.5 1.3s3.5-.6 3.5-1.3v-4"/>
                                    <path d="M8.5 11.5c0 .7 1.6 1.3 3.5 1.3s3.5-.6 3.5-1.3"/>
                                </svg>
                            </div>
                            <h2 class="ds-card-title">Welcome back</h2>
                            <p class="ds-card-subtitle">Sign in to your secure workspace.</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    with st.form("login_form"):
                        username = st.text_input(
                            "Username",
                            placeholder="Username",
                            label_visibility="collapsed",
                            icon=":material/person:",
                        )
                        password = st.text_input(
                            "Password",
                            type="password",
                            placeholder="Password",
                            label_visibility="collapsed",
                            icon=":material/lock:",
                        )
                        submitted = st.form_submit_button(
                            "Sign in securely →",
                            type="primary",
                            use_container_width=True,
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

                    st.markdown(
                        """
                        <div class="ds-card-separator">
                            <span class="ds-card-sep-label">
                                <svg width="13" height="13" viewBox="0 0 24 24" fill="none"
                                    stroke="currentColor" stroke-width="2"
                                    stroke-linecap="round" stroke-linejoin="round"
                                    aria-hidden="true">
                                    <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>
                                    <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
                                </svg>
                                Protected authentication
                            </span>
                        </div>
                        <p class="ds-card-support">Need help? <span>Contact Support</span></p>
                        """,
                        unsafe_allow_html=True,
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
