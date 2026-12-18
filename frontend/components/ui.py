"""Reusable enterprise UI components for DataShield Streamlit views."""

import html
from typing import Iterable

import streamlit as st

TONE_MAP = {
    "ALLOW": "success",
    "ALLOWED": "success",
    "APPROVED": "success",
    "COMPLETED": "success",
    "ENABLED": "success",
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
    "ANALYST": "info",
    "SUPPORT": "teal",
    "AUDITOR": "neutral",
    "ADMIN": "info",
    "DENY": "danger",
    "DENIED": "danger",
    "FAILED": "danger",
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
    badge_markup = badge_html(badge) if badge else ""
    st.markdown(
        f"""
        <div class="ds-page-header">
            <div class="ds-breadcrumb">{safe_crumb}</div>
            <div class="ds-page-title-row">
                <h1 class="ds-page-title">{safe_title}</h1>
                <div>{badge_markup}</div>
            </div>
            <p class="ds-page-subtitle">{safe_sub}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str | None = None) -> None:
    """Render a clean section heading with optional muted subtitle."""
    sub_html = f'<div class="ds-section-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div class="ds-section-header">
            <h3 class="ds-section-title">{html.escape(title)}</h3>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str | int,
    delta: str | None = None,
    tone: str = "neutral",
) -> None:
    """Render a crisp KPI metric card with an optional semantic top accent."""
    safe_label = html.escape(str(label))
    safe_val = html.escape(str(value))
    safe_tone = (
        tone if tone in {"teal", "blue", "success", "warning", "danger", "neutral"} else "neutral"
    )
    delta_html = f'<div class="ds-kpi-delta">{html.escape(delta)}</div>' if delta else ""
    st.markdown(
        f"""
        <div class="ds-kpi-card ds-tone-{safe_tone}">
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


def render_meta_strip(parts: Iterable[str]) -> None:
    """Render a compact metadata strip containing pre-formatted safe text/HTML."""
    joined = " &nbsp;·&nbsp; ".join(parts)
    st.markdown(
        f'<div class="ds-meta-strip">{joined}</div>',
        unsafe_allow_html=True,
    )


def render_security_pipeline(steps: list[dict[str, str]]) -> None:
    """Render the 5-stage DataShield security enforcement pipeline.

    Each step dict supports: index, name, detail, and optional status ('passed'|'blocked').
    """
    cards: list[str] = []
    for step in steps:
        blocked_cls = " ds-pipe-blocked" if step.get("status") == "blocked" else ""
        idx = html.escape(step.get("index", ""))
        name = html.escape(step.get("name", ""))
        detail = html.escape(step.get("detail", ""))
        cards.append(
            f'<div class="ds-pipe-step{blocked_cls}">'
            f'<div class="ds-pipe-idx">{idx}</div>'
            f'<div class="ds-pipe-name">{name}</div>'
            f'<div class="ds-pipe-detail">{detail}</div>'
            f"</div>"
        )
    st.markdown(
        f'<div class="ds-pipeline-grid">{"".join(cards)}</div>',
        unsafe_allow_html=True,
    )
