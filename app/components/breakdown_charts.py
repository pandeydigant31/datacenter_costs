"""Plotly charts for cost breakdowns — dark data-center theme."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import streamlit as st
from dccc.config import (
    CalculatorResult,
    CATEGORY_COLORS,
    COST_TYPE_COLORS,
    CHART_BG,
    CHART_GRID_COLOR,
    CHART_TEXT_COLOR,
)


def _dark_layout(**overrides) -> dict:
    """Shared dark-theme layout settings for all charts."""
    base = dict(
        template="plotly_dark",
        paper_bgcolor=CHART_BG,
        plot_bgcolor=CHART_BG,
        font=dict(family="monospace", color=CHART_TEXT_COLOR, size=12),
        margin=dict(t=50, b=20, l=20, r=20),
        height=370,
        xaxis=dict(gridcolor=CHART_GRID_COLOR, zerolinecolor=CHART_GRID_COLOR),
        yaxis=dict(gridcolor=CHART_GRID_COLOR, zerolinecolor=CHART_GRID_COLOR),
    )
    base.update(overrides)
    return base


def render_pie_chart(result: CalculatorResult) -> None:
    """Donut chart: cost by category (power / cooling / infrastructure)."""
    cats = result.by_category()
    df = pd.DataFrame([
        {"Category": k.title(), "Cost": v}
        for k, v in cats.items()
    ])
    color_map = {k.title(): CATEGORY_COLORS.get(k, "#999") for k in cats}

    fig = px.pie(
        df,
        names="Category",
        values="Cost",
        color="Category",
        color_discrete_map=color_map,
        hole=0.45,
    )
    fig.update_traces(
        textinfo="label+percent",
        textposition="outside",
        textfont=dict(color=CHART_TEXT_COLOR),
        marker=dict(line=dict(color=CHART_BG, width=2)),
    )
    fig.update_layout(**_dark_layout(
        title=dict(text="Cost by System", font=dict(size=14)),
        showlegend=False,
    ))
    st.plotly_chart(fig, use_container_width=True)


def render_stacked_bar(result: CalculatorResult) -> None:
    """Stacked bar: material / installation / engineering by category."""
    rows = []
    for s in result.subsystems:
        for cost_type, val in [
            ("Material", s.material_cost),
            ("Installation", s.installation_cost),
            ("Engineering", s.engineering_cost),
        ]:
            rows.append({
                "Category": s.category.title(),
                "Cost Type": cost_type,
                "Cost": val,
            })

    df = pd.DataFrame(rows).groupby(["Category", "Cost Type"], as_index=False)["Cost"].sum()

    fig = px.bar(
        df,
        x="Category",
        y="Cost",
        color="Cost Type",
        color_discrete_map={
            "Material": COST_TYPE_COLORS["material"],
            "Installation": COST_TYPE_COLORS["installation"],
            "Engineering": COST_TYPE_COLORS["engineering"],
        },
        barmode="stack",
    )
    fig.update_layout(**_dark_layout(
        title=dict(text="Cost by Type", font=dict(size=14)),
        yaxis_title="Cost ($)",
    ))
    st.plotly_chart(fig, use_container_width=True)


def render_tornado(result: CalculatorResult) -> None:
    """Horizontal bar: subsystems ranked by total cost ($/W)."""
    it_watts = result.inputs.it_load_kw * 1000
    data = sorted(
        [
            {"Subsystem": s.display_name, "$/W": s.total_cost / it_watts, "Category": s.category.title()}
            for s in result.subsystems
        ],
        key=lambda d: d["$/W"],
        reverse=True,
    )
    df = pd.DataFrame(data)

    fig = px.bar(
        df,
        x="$/W",
        y="Subsystem",
        color="Category",
        color_discrete_map={k.title(): v for k, v in CATEGORY_COLORS.items()},
        orientation="h",
    )
    fig.update_layout(**_dark_layout(
        title=dict(text="Subsystem Cost Ranking ($/W)", font=dict(size=14)),
        yaxis=dict(autorange="reversed", gridcolor=CHART_GRID_COLOR),
        height=max(370, len(data) * 30),
    ))
    st.plotly_chart(fig, use_container_width=True)
