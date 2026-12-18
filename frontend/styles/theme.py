"""Global enterprise design system CSS for DataShield (Banking Security & Governance)."""

import streamlit as st

ENTERPRISE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
    --ds-navy: #102A43;
    --ds-navy-light: #243B53;
    --ds-teal: #0F766E;
    --ds-blue: #2563EB;
    --ds-bg-main: #F1F5F9;
    --ds-bg-surface: #FFFFFF;
    --ds-bg-subtle: #F8FAFC;
    --ds-border: #E2E8F0;
    --ds-border-strong: #CBD5E1;
    --ds-text-primary: #172B4D;
    --ds-text-secondary: #475569;
    --ds-text-muted: #64748B;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    color: var(--ds-text-primary);
}

code, pre, .ds-mono {
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace !important;
}

.block-container {
    padding-top: 1.75rem;
    padding-bottom: 3rem;
    max-width: 1360px;
}

/* Sidebar refinement */
section[data-testid="stSidebar"] {
    background-color: var(--ds-bg-surface);
    border-right: 1px solid var(--ds-border);
}

/* Page header */
.ds-page-header {
    background: var(--ds-bg-surface);
    border: 1px solid var(--ds-border);
    border-left: 4px solid var(--ds-navy);
    border-radius: 8px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.25rem;
}
.ds-breadcrumb {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--ds-blue);
    margin-bottom: 0.35rem;
}
.ds-page-title-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    flex-wrap: wrap;
}
.ds-page-title {
    font-size: 1.55rem;
    font-weight: 700;
    color: var(--ds-navy);
    margin: 0;
    line-height: 1.25;
}
.ds-page-subtitle {
    font-size: 0.92rem;
    color: var(--ds-text-secondary);
    margin-top: 0.4rem;
    margin-bottom: 0;
    line-height: 1.5;
}

/* Section headers */
.ds-section-header {
    margin: 1.25rem 0 0.65rem 0;
}
.ds-section-title {
    font-size: 1.05rem;
    font-weight: 600;
    color: var(--ds-navy);
    margin: 0;
}
.ds-section-sub {
    font-size: 0.82rem;
    color: var(--ds-text-muted);
    margin-top: 0.15rem;
}

/* KPI Cards */
.ds-kpi-card {
    background: var(--ds-bg-surface);
    border: 1px solid var(--ds-border);
    border-top: 3px solid var(--ds-navy);
    border-radius: 8px;
    padding: 0.95rem 1.15rem;
    height: 100%;
}
.ds-kpi-card.ds-tone-teal    { border-top-color: var(--ds-teal); }
.ds-kpi-card.ds-tone-blue    { border-top-color: var(--ds-blue); }
.ds-kpi-card.ds-tone-success { border-top-color: #059669; }
.ds-kpi-card.ds-tone-warning { border-top-color: #D97706; }
.ds-kpi-card.ds-tone-danger  { border-top-color: #DC2626; }
.ds-kpi-card.ds-tone-neutral { border-top-color: var(--ds-navy); }

.ds-kpi-label {
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: var(--ds-text-muted);
    margin-bottom: 0.35rem;
}
.ds-kpi-value {
    font-size: 1.55rem;
    font-weight: 700;
    color: var(--ds-navy);
    line-height: 1.2;
}
.ds-kpi-delta {
    font-size: 0.76rem;
    color: var(--ds-text-secondary);
    margin-top: 0.35rem;
}

/* Semantic Badges */
.ds-badge {
    display: inline-block;
    padding: 0.16rem 0.55rem;
    border-radius: 4px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.03em;
    border: 1px solid transparent;
    vertical-align: middle;
}
.ds-badge-success { background: #ECFDF5; color: #047857; border-color: #A7F3D0; }
.ds-badge-warning { background: #FFFBEB; color: #B45309; border-color: #FDE68A; }
.ds-badge-danger  { background: #FEF2F2; color: #B91C1C; border-color: #FECACA; }
.ds-badge-info    { background: #EFF6FF; color: #1D4ED8; border-color: #BFDBFE; }
.ds-badge-teal    { background: #F0FDFA; color: #0F766E; border-color: #99F6E4; }
.ds-badge-neutral { background: #F1F5F9; color: #334155; border-color: #CBD5E1; }

/* Empty state */
.ds-empty-state {
    background: var(--ds-bg-surface);
    border: 1px dashed var(--ds-border-strong);
    border-radius: 8px;
    padding: 2rem 1.5rem;
    text-align: center;
    margin: 0.75rem 0;
}
.ds-empty-title {
    font-size: 0.98rem;
    font-weight: 600;
    color: var(--ds-navy);
    margin-bottom: 0.3rem;
}
.ds-empty-desc {
    font-size: 0.85rem;
    color: var(--ds-text-secondary);
    margin: 0;
}

/* Session card in sidebar */
.ds-session-card {
    background: var(--ds-bg-subtle);
    border: 1px solid var(--ds-border);
    border-radius: 8px;
    padding: 0.8rem 0.95rem;
    margin-bottom: 0.75rem;
}
.ds-session-user {
    font-weight: 600;
    font-size: 0.92rem;
    color: var(--ds-navy);
}
.ds-session-meta {
    font-size: 0.74rem;
    color: var(--ds-text-muted);
    margin-top: 0.15rem;
}

/* Security Pipeline Stepper (Query Workbench) */
.ds-pipeline-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 0.65rem;
    margin: 0.75rem 0 1rem 0;
}
@media (max-width: 900px) {
    .ds-pipeline-grid {
        grid-template-columns: 1fr;
    }
}
.ds-pipe-step {
    background: var(--ds-bg-surface);
    border: 1px solid var(--ds-border);
    border-top: 3px solid var(--ds-teal);
    border-radius: 6px;
    padding: 0.65rem 0.75rem;
}
.ds-pipe-step.ds-pipe-blocked {
    border-top-color: #DC2626;
    background: #FEF2F2;
}
.ds-pipe-idx {
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--ds-teal);
}
.ds-pipe-step.ds-pipe-blocked .ds-pipe-idx {
    color: #B91C1C;
}
.ds-pipe-name {
    font-size: 0.84rem;
    font-weight: 600;
    color: var(--ds-navy);
    margin: 0.15rem 0;
}
.ds-pipe-detail {
    font-size: 0.74rem;
    color: var(--ds-text-secondary);
    line-height: 1.35;
}

/* Key-value metadata strip */
.ds-meta-strip {
    background: var(--ds-bg-subtle);
    border: 1px solid var(--ds-border);
    border-radius: 6px;
    padding: 0.65rem 0.9rem;
    font-size: 0.82rem;
    color: var(--ds-text-secondary);
    margin-bottom: 0.85rem;
}
</style>
"""


def inject_theme() -> None:
    """Inject the DataShield enterprise CSS once per page render."""
    st.markdown(ENTERPRISE_CSS, unsafe_allow_html=True)
