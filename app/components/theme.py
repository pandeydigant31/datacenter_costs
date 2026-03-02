"""
Data center control-room theme — custom CSS injection.

Streamlit's config.toml handles the base dark palette and font.
This module handles everything config.toml can't:
  - Metric card styling (glow, borders, typography)
  - Sidebar refinements
  - Tab styling
  - Table row styling
  - Custom header/footer HTML
"""

from __future__ import annotations

import streamlit as st

# ---------------------------------------------------------------------------
# Design tokens (keep in sync with config.toml)
# ---------------------------------------------------------------------------
BG_PRIMARY = "#0a0e1a"
BG_SURFACE = "#111827"
BG_ELEVATED = "#1a2035"
BORDER_SUBTLE = "rgba(0, 212, 255, 0.12)"
BORDER_ACCENT = "rgba(0, 212, 255, 0.30)"
CYAN = "#00d4ff"
GREEN = "#10b981"
AMBER = "#f59e0b"
TEXT = "#e2e8f0"
TEXT_MUTED = "#94a3b8"
TEXT_DIM = "#64748b"


def inject_theme() -> None:
    """Inject the full custom CSS into the Streamlit page. Call once at app start."""
    st.markdown(_CSS, unsafe_allow_html=True)


_CSS = f"""
<style>
/* ===== GLOBAL ===== */

/* Tighten up the main block padding */
.block-container {{
    padding-top: 2rem;
    padding-bottom: 1rem;
}}

/* ===== METRIC CARDS ===== */

/* Target the st.metric wrapper */
[data-testid="stMetric"] {{
    background: {BG_SURFACE};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 10px;
    padding: 1rem 1.2rem;
    box-shadow: 0 0 18px rgba(0, 212, 255, 0.06);
    transition: box-shadow 0.3s ease, border-color 0.3s ease;
}}

[data-testid="stMetric"]:hover {{
    border-color: {BORDER_ACCENT};
    box-shadow: 0 0 24px rgba(0, 212, 255, 0.12);
}}

/* Metric label — small, uppercase, muted */
[data-testid="stMetric"] label {{
    text-transform: uppercase;
    font-size: 0.7rem;
    letter-spacing: 0.08em;
    color: {TEXT_MUTED} !important;
}}

/* Metric value — large, cyan, glowing */
[data-testid="stMetric"] [data-testid="stMetricValue"] {{
    font-size: 1.6rem;
    font-weight: 700;
    color: {CYAN} !important;
    text-shadow: 0 0 10px rgba(0, 212, 255, 0.25);
}}

/* ===== SIDEBAR ===== */

/* Sidebar section headers */
.stSidebar [data-testid="stHeadingWithActionElements"] {{
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: {TEXT_MUTED};
    border-bottom: 1px solid {BORDER_SUBTLE};
    padding-bottom: 0.4rem;
    margin-top: 0.8rem;
}}

/* ===== TABS ===== */

/* Active tab — cyan underline */
.stTabs [data-baseweb="tab-list"] button[aria-selected="true"] {{
    color: {CYAN} !important;
    border-bottom-color: {CYAN} !important;
}}

/* Inactive tab */
.stTabs [data-baseweb="tab-list"] button {{
    color: {TEXT_MUTED};
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}}

/* ===== DATAFRAME / TABLES ===== */

/* Make dataframes blend with the dark theme */
[data-testid="stDataFrame"] {{
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
    overflow: hidden;
}}

/* ===== DIVIDERS ===== */

hr {{
    border-color: {BORDER_SUBTLE};
    margin: 0.8rem 0;
}}

/* ===== EXPANDER ===== */

[data-testid="stExpander"] {{
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
    background: {BG_SURFACE};
}}

/* ===== PLOTLY CHARTS ===== */

/* Remove Plotly's default white border */
.stPlotlyChart {{
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
    overflow: hidden;
}}

/* ===== SLIDER TRACK ===== */

/* Subtle glow on active slider thumb */
[data-testid="stSlider"] [role="slider"] {{
    box-shadow: 0 0 8px rgba(0, 212, 255, 0.3);
}}

/* ===== CUSTOM CLASSES for HTML components ===== */

.dc-header {{
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin-bottom: 0.2rem;
}}

.dc-header h1 {{
    font-size: 1.5rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: {TEXT};
    margin: 0;
}}

.dc-header .accent {{
    color: {CYAN};
}}

.dc-subtitle {{
    font-size: 0.8rem;
    color: {TEXT_MUTED};
    margin-bottom: 1.5rem;
    letter-spacing: 0.03em;
}}

.dc-footer {{
    margin-top: 3rem;
    padding-top: 1rem;
    border-top: 1px solid {BORDER_SUBTLE};
    text-align: center;
    font-size: 0.72rem;
    color: {TEXT_DIM};
    letter-spacing: 0.04em;
}}

.dc-footer a {{
    color: {CYAN};
    text-decoration: none;
}}

.dc-footer a:hover {{
    text-decoration: underline;
}}

/* Sidebar branding */
.dc-sidebar-brand {{
    text-align: center;
    padding: 0.5rem 0 1rem 0;
    border-bottom: 1px solid {BORDER_SUBTLE};
    margin-bottom: 0.8rem;
}}

.dc-sidebar-brand .logo-text {{
    font-size: 0.85rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: {CYAN};
}}

.dc-sidebar-brand .logo-sub {{
    font-size: 0.65rem;
    color: {TEXT_DIM};
    letter-spacing: 0.06em;
    margin-top: 2px;
}}

/* Status badge */
.dc-status {{
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.25);
    border-radius: 999px;
    padding: 0.2rem 0.7rem;
    font-size: 0.7rem;
    color: {GREEN};
    letter-spacing: 0.05em;
}}

.dc-status .dot {{
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: {GREEN};
    box-shadow: 0 0 6px {GREEN};
}}
</style>
"""


def render_header() -> None:
    """Render the styled page header."""
    st.markdown(
        """
        <div class="dc-header">
            <h1><span class="accent">DC</span> Capital Cost Calculator</h1>
            <span class="dc-status"><span class="dot"></span> MODEL v0.1</span>
        </div>
        <div class="dc-subtitle">
            An open, educational replica of the
            <a href="https://www.se.com/ww/en/work/solutions/system/s1/data-center-and-network-systems/trade-off-tools/data-center-capital-cost-calculator/"
               target="_blank" style="color: #00d4ff;">Schneider Electric tool</a>.
            Accuracy: rough order of magnitude (&plusmn;20%).
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    """Render the page footer."""
    st.markdown(
        """
        <div class="dc-footer">
            Built with <a href="https://streamlit.io" target="_blank">Streamlit</a> &middot;
            Model coefficients reverse-engineered from industry benchmarks &middot;
            <a href="https://github.com" target="_blank">View on GitHub</a>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    """Render the sidebar branding / logo area."""
    st.sidebar.markdown(
        """
        <div class="dc-sidebar-brand">
            <div class="logo-text">&#9632; DC Cost Calc</div>
            <div class="logo-sub">Data Center Capital Cost Estimator</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
