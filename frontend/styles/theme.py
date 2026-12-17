"""Global enterprise design system CSS for DataShield ('Obsidian Vault' light theme)."""

import streamlit as st

ENTERPRISE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --ds-bg-canvas: #F8FAFC;
    --ds-bg-surface: #FFFFFF;
    --ds-bg-subtle: #F1F5F9;
    --ds-border: #E2E8F0;
    --ds-text-primary: #0F172A;
    --ds-text-secondary: #475569;
    --ds-text-muted: #64748B;
    --ds-brand: #0F4C81;
    --ds-brand-hover: #0A365C;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    color: var(--ds-text-primary);
}

code, pre, .ds-mono {
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace !important;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1320px;
}

/* Sidebar refinement */
section[data-testid="stSidebar"] {
    background-color: var(--ds-bg-subtle);
    border-right: 1px solid var(--ds-border);
}

/* Page header */
.ds-page-header {
    background: var(--ds-bg-surface);
    border: 1px solid var(--ds-border);
    border-radius: 8px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.25rem;
}
.ds-breadcrumb {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--ds-brand);
    margin-bottom: 0.35rem;
}
.ds-page-title {
    font-size: 1.625rem;
    font-weight: 700;
    color: var(--ds-text-primary);
    margin: 0;
    line-height: 1.25;
}
.ds-page-subtitle {
    font-size: 0.9375rem;
    color: var(--ds-text-secondary);
    margin-top: 0.35rem;
    margin-bottom: 0;
}

/* KPI Cards */
.ds-kpi-card {
    background: var(--ds-bg-surface);
    border: 1px solid var(--ds-border);
    border-radius: 8px;
    padding: 1rem 1.25rem;
    height: 100%;
}
.ds-kpi-label {
    font-size: 0.8125rem;
    font-weight: 500;
    color: var(--ds-text-secondary);
    margin-bottom: 0.4rem;
}
.ds-kpi-value {
    font-size: 1.625rem;
    font-weight: 700;
    color: var(--ds-text-primary);
    line-height: 1.2;
}
.ds-kpi-delta {
    font-size: 0.75rem;
    color: var(--ds-text-muted);
    margin-top: 0.35rem;
}

/* Badges */
.ds-badge {
    display: inline-block;
    padding: 0.15rem 0.55rem;
    border-radius: 4px;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.02em;
    border: 1px solid transparent;
}
.ds-badge-success { background: #ECFDF5; color: #047857; border-color: #A7F3D0; }
.ds-badge-warning { background: #FFFBEB; color: #B45309; border-color: #FDE68A; }
.ds-badge-danger  { background: #FEF2F2; color: #B91C1C; border-color: #FECACA; }
.ds-badge-info    { background: #EFF6FF; color: #1D4ED8; border-color: #BFDBFE; }
.ds-badge-neutral { background: #F1F5F9; color: #334155; border-color: #CBD5E1; }

/* Empty state */
.ds-empty-state {
    background: var(--ds-bg-surface);
    border: 1px dashed #CBD5E1;
    border-radius: 8px;
    padding: 2.25rem 1.5rem;
    text-align: center;
    margin: 1rem 0;
}
.ds-empty-title {
    font-size: 1rem;
    font-weight: 600;
    color: var(--ds-text-primary);
    margin-bottom: 0.35rem;
}
.ds-empty-desc {
    font-size: 0.875rem;
    color: var(--ds-text-secondary);
    margin: 0;
}

/* Session card in sidebar */
.ds-session-card {
    background: var(--ds-bg-surface);
    border: 1px solid var(--ds-border);
    border-radius: 8px;
    padding: 0.85rem 1rem;
    margin-bottom: 0.75rem;
}
.ds-session-user {
    font-weight: 600;
    font-size: 0.9375rem;
    color: var(--ds-text-primary);
}
.ds-session-meta {
    font-size: 0.75rem;
    color: var(--ds-text-muted);
    margin-top: 0.2rem;
}
</style>
"""


def inject_theme() -> None:
    """Inject the DataShield enterprise CSS once per page render."""
    st.markdown(ENTERPRISE_CSS, unsafe_allow_html=True)
