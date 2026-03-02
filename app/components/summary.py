"""Summary metric cards at the top of the dashboard."""

from __future__ import annotations

import streamlit as st
from dccc.config import CalculatorResult
from dccc.utils import fmt_currency


def render_summary_cards(result: CalculatorResult) -> None:
    """Render the four headline metric cards.

    Uses st.metric — the CSS glow/border treatment is handled
    globally by theme.py targeting [data-testid="stMetric"].
    """
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "TOTAL CAPITAL COST",
            fmt_currency(result.total_cost),
        )
    with col2:
        st.metric(
            "COST PER WATT",
            f"${result.cost_per_watt:.2f}/W",
        )
    with col3:
        st.metric(
            "NUMBER OF RACKS",
            f"{result.derived['num_racks']:,}",
        )
    with col4:
        st.metric(
            "WHITE SPACE",
            f"{result.derived['white_space_sqft']:,.0f} sqft",
        )
