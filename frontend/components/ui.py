"""Reusable enterprise UI components for DataShield Streamlit views."""

import html

import streamlit as st

TONE_MAP = {
    "ALLOW": "success",
    "ALLOWED": "success",
    "APPROVED": "success",
    "COMPLETED": "success",
    "PUBLIC": "success",
    "MASK": "warning",
    "MASKED": "warning",
    "PENDING": "warning",
    "PARTIAL_MASK": "warning",
    "NUMERIC_BUCKET": "warning",
    "NUMERIC_ROUND": "warning",
    "OVERRIDDEN": "info",
    "FINANCIAL_CONFIDENTIAL": "info",
    "HMAC_PSEUDONYM": "info",
    "DENY": "danger",
    "DENIED": "danger",
    "REDACT": "danger",
    "PII_HIGH": "danger",
}


def tone_for_label(label: str) -> str:
    """Map a status, tag, or masking action to a semantic badge tone."""
    return TONE_MAP.get(label.upper(), "neutral")


def badge_html(label: str, tone: str | None = None) -> str:
    """Return safe HTML for a compact semantic status badge."""
    resolved_tone = tone or tone_for_label(label)
    safe_label = html.escape(str(label))
    return f'<span class="ds-badge ds-badge-{resolved_tone}">{safe_label}</span>'


def render_page_header(
    title: str,
    subtitle: str,
    breadcrumb: str,
    badge: str | None = None,
) -> None:
    """Render a consistent enterprise page header with breadcrumb and optional badge."""
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    safe_crumb = html.escape(breadcrumb)
    badge_markup = f" &nbsp;{badge_html(badge)}" if badge else ""
    st.markdown(
        f"""
        <div class="ds-page-header">
            <div class="ds-breadcrumb">{safe_crumb}</div>
            <h1 class="ds-page-title">{safe_title}{badge_markup}</h1>
            <p class="ds-page-subtitle">{safe_sub}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str | int, delta: str | None = None) -> None:
    """Render a crisp KPI metric card."""
    safe_label = html.escape(str(label))
    safe_val = html.escape(str(value))
    delta_html = (
        f'<div class="ds-kpi-delta">{html.escape(delta)}</div>' if delta else ""
    )
    st.markdown(
        f"""
        <div class="ds-kpi-card">
            <div class="ds-kpi-label">{safe_label}</div>
            <div class="ds-kpi-value">{safe_val}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, description: str) -> None:
    """Render a clean, intentional empty state box."""
    st.markdown(
        f"""
        <div class="ds-empty-state">
            <div class="ds-empty-title">{html.escape(title)}</div>
            <p class="ds-empty-desc">{html.escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
