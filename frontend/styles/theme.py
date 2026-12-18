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


LOGIN_CSS = """
<style>
@keyframes dsFadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}

@keyframes dsCardUp {
    from { opacity: 0; transform: translateY(14px); }
    to { opacity: 1; transform: translateY(0); }
}

@keyframes dsAmbientPulse {
    0%, 100% { opacity: 0.88; transform: translateY(0px); }
    50% { opacity: 1; transform: translateY(-4px); }
}

/* Scope layout overrides strictly to unauthenticated login render */
html, body, [data-testid="stAppViewContainer"] {
    overflow-x: hidden;
}

section[data-testid="stSidebar"],
button[data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"] {
    display: none !important;
}

header[data-testid="stHeader"] {
    display: none !important;
}

section[data-testid="stMain"] > div,
[data-testid="stMainBlockContainer"],
.block-container {
    padding: 0 !important;
    max-width: 100% !important;
    margin: 0 !important;
}

section[data-testid="stMain"] [data-testid="stVerticalBlock"] {
    gap: 0 !important;
}

@media (min-width: 901px) {
    html, body, [data-testid="stAppViewContainer"], section[data-testid="stMain"] {
        overflow: hidden !important;
        height: 100vh !important;
    }
    .st-key-ds_login_page {
        position: fixed !important;
        inset: 0 !important;
        width: 100vw !important;
        height: 100vh !important;
        overflow: hidden !important;
        z-index: 10 !important;
    }
    .st-key-ds_login_page [data-testid="stHorizontalBlock"],
    .st-key-ds_login_left,
    .st-key-ds_login_right {
        height: 100vh !important;
    }
}

.st-key-ds_login_page {
    min-height: 100vh;
    width: 100%;
    animation: dsFadeIn 300ms ease-out both;
}

.st-key-ds_login_page [data-testid="stHorizontalBlock"] {
    gap: 0 !important;
    min-height: 100vh;
    align-items: stretch;
}

/* Left Branding Panel */
.st-key-ds_login_left {
    background:
        radial-gradient(
            circle at 65% 76%,
            rgba(45, 212, 191, 0.18) 0%,
            rgba(15, 118, 110, 0.07) 36%,
            transparent 64%
        ),
        linear-gradient(155deg, #0D2238 0%, #102A43 52%, #0B1E32 100%);
    min-height: 100vh;
    padding: clamp(1.5rem, 3.4vh, 2.6rem) 3.25rem clamp(1.1rem, 2.4vh, 1.85rem) 3.5rem;
    position: relative;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}

.ds-login-bg-curves {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 0;
}

.ds-login-left-inner {
    position: relative;
    z-index: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: calc(100vh - clamp(2.6rem, 5.8vh, 4.45rem));
}

.ds-login-brand {
    display: flex;
    align-items: center;
    gap: 0.95rem;
    margin-bottom: clamp(1.15rem, 2.8vh, 2rem);
}

.ds-login-logo-wrap {
    width: 50px;
    height: 50px;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.97);
    padding: 5px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.24);
    flex-shrink: 0;
}

.ds-login-logo-wrap img {
    width: 100%;
    height: 100%;
    object-fit: contain;
}

.ds-login-brand-name {
    font-size: 1.7rem;
    font-weight: 700;
    color: #FFFFFF;
    letter-spacing: -0.02em;
}

.ds-login-headline {
    font-size: clamp(2.05rem, 3vw, 2.75rem);
    font-weight: 700;
    line-height: 1.14;
    letter-spacing: -0.025em;
    margin: 0 0 clamp(0.65rem, 1.4vh, 1rem) 0;
}

.ds-headline-white {
    color: #FFFFFF;
    display: block;
}

.ds-headline-teal {
    color: #2DD4BF;
    display: block;
}

.ds-login-sub {
    font-size: clamp(0.98rem, 1.15vw, 1.08rem);
    color: #CBD5E1;
    line-height: 1.55;
    margin: 0 0 clamp(1.1rem, 2.4vh, 1.75rem) 0;
}

.ds-feature-list {
    display: flex;
    flex-direction: column;
    gap: clamp(0.55rem, 1.3vh, 0.9rem);
    margin-bottom: 0.5rem;
}

.ds-feature-item {
    display: flex;
    align-items: center;
    gap: 0.95rem;
    color: #E2E8F0;
    font-size: 1rem;
    font-weight: 500;
    padding: 0.25rem 0.5rem;
    margin-left: -0.5rem;
    border-radius: 8px;
    transition: transform 200ms ease, background-color 200ms ease, color 200ms ease;
}

.ds-feature-item:hover {
    transform: translateX(4px);
    background: rgba(255, 255, 255, 0.04);
    color: #FFFFFF;
}

.ds-feature-icon {
    width: 38px;
    height: 38px;
    border-radius: 9999px;
    background: rgba(45, 212, 191, 0.1);
    border: 1px solid rgba(45, 212, 191, 0.3);
    color: #2DD4BF;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.ds-login-illustration {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    padding-right: clamp(0.5rem, 2.2vw, 2.25rem);
    margin-top: clamp(-2.25rem, -2.8vh, -0.5rem);
    margin-bottom: clamp(0.5rem, 2vh, 1.5rem);
    animation: dsAmbientPulse 6s ease-in-out infinite;
}

.ds-login-illustration svg {
    width: clamp(340px, 34vw, 450px);
    height: clamp(220px, 31vh, 295px);
    max-width: 100%;
}

/* Right Login Panel */
.st-key-ds_login_right {
    background:
        radial-gradient(circle at 90% 10%, rgba(20, 184, 166, 0.12) 0%, transparent 45%),
        radial-gradient(circle at 12% 88%, rgba(37, 99, 235, 0.06) 0%, transparent 45%),
        #F8FAFC;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: clamp(1.25rem, 3vh, 2.25rem) 2.25rem;
}

.st-key-ds_login_card {
    background: #FFFFFF !important;
    max-width: 420px !important;
    width: 100% !important;
    margin: 0 auto !important;
    border-radius: 16px !important;
    border: 1px solid #E2E8F0 !important;
    box-shadow:
        0 18px 42px -14px rgba(16, 42, 67, 0.12),
        0 4px 14px -4px rgba(16, 42, 67, 0.05) !important;
    padding: 2.35rem 2.25rem 2rem 2.25rem !important;
    animation: dsCardUp 320ms cubic-bezier(0.16, 1, 0.3, 1) both;
}

.st-key-ds_login_card [data-testid="stVerticalBlock"] {
    gap: 0.85rem !important;
}

.ds-card-header {
    text-align: center;
    margin-bottom: 0.45rem;
}

.ds-card-icon {
    width: 56px;
    height: 56px;
    margin: 0 auto 0.95rem auto;
    border-radius: 14px;
    background: #F0FDFA;
    border: 1px solid #CCFBF1;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #0F766E;
}

.ds-card-title {
    font-size: 1.62rem;
    font-weight: 700;
    color: #102A43;
    margin: 0 0 0.35rem 0;
    letter-spacing: -0.02em;
}

.ds-card-subtitle {
    font-size: 0.94rem;
    color: #64748B;
    margin: 0;
}

/* Form & Input Polish inside Login Card */
.st-key-ds_login_card [data-testid="stForm"] {
    border: none !important;
    padding: 0 !important;
    background: transparent !important;
}

.st-key-ds_login_card [data-baseweb="input"] {
    border-radius: 10px !important;
    border: 1px solid #CBD5E1 !important;
    background-color: #FFFFFF !important;
    min-height: 48px !important;
    transition: border-color 180ms ease, box-shadow 180ms ease !important;
}

.st-key-ds_login_card [data-baseweb="input"]:focus-within {
    border-color: #0F766E !important;
    box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.14) !important;
}

.st-key-ds_login_card [data-testid="stFormSubmitButton"] button {
    background-color: #0F766E !important;
    border: 1px solid #0F766E !important;
    color: #FFFFFF !important;
    border-radius: 10px !important;
    min-height: 48px !important;
    font-weight: 600 !important;
    font-size: 1rem !important;
    margin-top: 0.25rem !important;
    transition: background-color 180ms ease, transform 150ms ease, box-shadow 180ms ease !important;
}

.st-key-ds_login_card [data-testid="stFormSubmitButton"] button:hover {
    background-color: #0D665F !important;
    border-color: #0D665F !important;
    box-shadow: 0 6px 16px rgba(15, 118, 110, 0.24) !important;
    transform: translateY(-1px);
}

.st-key-ds_login_card [data-testid="stFormSubmitButton"] button:active {
    background-color: #0B554F !important;
    transform: translateY(0);
}

.ds-card-separator {
    display: flex;
    align-items: center;
    gap: 0.65rem;
    margin: 1.35rem 0 0.9rem 0;
    color: #64748B;
    font-size: 0.78rem;
    font-weight: 500;
}

.ds-card-separator::before,
.ds-card-separator::after {
    content: "";
    flex: 1;
    height: 1px;
    background: #E2E8F0;
}

.ds-card-sep-label {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    white-space: nowrap;
}

.ds-card-support {
    text-align: center;
    font-size: 0.82rem;
    color: #64748B;
    margin: 0;
}

.ds-card-support span {
    color: #0F766E;
    font-weight: 500;
}

/* Responsive stacking for tablet & mobile */
@media (max-width: 900px) {
    .st-key-ds_login_page [data-testid="stHorizontalBlock"] {
        min-height: auto;
    }
    .st-key-ds_login_left {
        min-height: auto;
        padding: 1.15rem 1.25rem 1.1rem 1.25rem;
    }
    .ds-login-left-inner {
        min-height: auto;
    }
    .ds-login-brand {
        margin-bottom: 0.75rem;
    }
    .ds-login-logo-wrap {
        width: 36px;
        height: 36px;
    }
    .ds-login-brand-name {
        font-size: 1.3rem;
    }
    .ds-login-headline {
        font-size: 1.4rem;
        margin-bottom: 0.45rem;
    }
    .ds-login-sub {
        margin-bottom: 0.75rem;
        font-size: 0.86rem;
    }
    .ds-feature-list {
        gap: 0.35rem;
        margin-bottom: 0;
    }
    .ds-feature-item {
        font-size: 0.84rem;
        padding: 0.1rem 0.25rem;
        gap: 0.6rem;
    }
    .ds-feature-icon {
        width: 26px;
        height: 26px;
    }
    .ds-login-illustration {
        display: none;
    }
    .st-key-ds_login_right {
        min-height: auto;
        padding: 1.25rem 1rem 2rem 1rem;
    }
    .st-key-ds_login_card {
        padding: 1.5rem 1.25rem 1.35rem 1.25rem !important;
    }
}

@media (prefers-reduced-motion: reduce) {
    .st-key-ds_login_page,
    .st-key-ds_login_card,
    .ds-login-illustration {
        animation: none !important;
    }
    .ds-feature-item,
    .st-key-ds_login_card [data-baseweb="input"],
    .st-key-ds_login_card [data-testid="stFormSubmitButton"] button {
        transition: none !important;
    }
}
</style>
"""


def inject_login_theme() -> None:
    """Inject scoped CSS for the unauthenticated split-screen login page only."""
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)
