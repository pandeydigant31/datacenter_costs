"""Detailed subsystem cost table — dark theme compatible."""

from __future__ import annotations

import pandas as pd
import streamlit as st
from dccc.config import CalculatorResult


def render_subsystem_table(result: CalculatorResult) -> None:
    """Render a detailed table of all subsystem costs."""
    records = result.to_records()
    df = pd.DataFrame(records)

    # Format currency columns
    for col in ["Material ($)", "Installation ($)", "Engineering ($)", "Total ($)"]:
        df[col] = df[col].apply(lambda v: f"${v:,.0f}")
    df["$/W"] = df["$/W"].apply(lambda v: f"${v:.3f}")
    df["% of Total"] = df["% of Total"].apply(lambda v: f"{v:.1f}%")

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Subsystem": st.column_config.TextColumn(width="medium"),
            "Category": st.column_config.TextColumn(width="small"),
            "Total ($)": st.column_config.TextColumn(width="small"),
            "$/W": st.column_config.TextColumn(width="small"),
            "% of Total": st.column_config.TextColumn(width="small"),
        },
    )
