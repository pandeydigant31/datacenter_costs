"""
Data Center Capital Cost Calculator — Streamlit Application

An educational replica of the Schneider Electric Data Center Capital Cost
Calculator.  Every formula and coefficient is transparent.

Run with:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import streamlit as st

from dccc.model.calculator import CostCalculator
from dccc.validation.sanity import check_result

from app.components.theme import inject_theme, render_header, render_footer, render_sidebar_brand
from app.components.sidebar import render_sidebar
from app.components.summary import render_summary_cards
from app.components.breakdown_charts import render_pie_chart, render_stacked_bar, render_tornado
from app.components.subsystem_table import render_subsystem_table
from app.components.methodology import render_methodology


def main() -> None:
    st.set_page_config(
        page_title="DC Capital Cost Calculator",
        page_icon="🔌",
        layout="wide",
    )

    # --- Theme injection (must be first) ---
    inject_theme()

    # --- Sidebar ---
    render_sidebar_brand()
    inputs = render_sidebar()

    # --- Header ---
    render_header()

    # --- Calculate ---
    calc = CostCalculator()
    result = calc.calculate(inputs)

    # --- Sanity warnings ---
    warnings = check_result(result)
    if warnings:
        for w in warnings:
            st.warning(w)

    # --- Summary cards ---
    render_summary_cards(result)

    # --- Tabs ---
    tab_overview, tab_detail, tab_howto = st.tabs([
        "Cost Overview",
        "Subsystem Detail",
        "How This Works",
    ])

    with tab_overview:
        col1, col2 = st.columns(2)
        with col1:
            render_pie_chart(result)
        with col2:
            render_stacked_bar(result)

        st.subheader("Subsystem Cost Ranking")
        render_tornado(result)

    with tab_detail:
        st.subheader("Subsystem Cost Breakdown")
        render_subsystem_table(result)

        st.subheader("Derived Quantities")
        dcol1, dcol2, dcol3, dcol4 = st.columns(4)
        with dcol1:
            st.metric("Racks", f"{result.derived['num_racks']:,.0f}")
        with dcol2:
            st.metric("White Space", f"{result.derived['white_space_sqft']:,.0f} sqft")
        with dcol3:
            st.metric("Building Area", f"{result.derived['total_building_sqft']:,.0f} sqft")
        with dcol4:
            st.metric("Cooling Load", f"{result.derived['cooling_load_kw']:,.0f} kW")

    with tab_howto:
        render_methodology(result)

    # --- Footer ---
    render_footer()


if __name__ == "__main__":
    main()
