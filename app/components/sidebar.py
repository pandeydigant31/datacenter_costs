"""Sidebar input controls for the calculator."""

from __future__ import annotations

import streamlit as st
from dccc.config import (
    CalculatorInputs,
    RedundancyLevel,
    CoolingArchitecture,
    PowerDistribution,
    ContainmentType,
    COOLING_ARCHITECTURE,
    POWER_DISTRIBUTION,
    REDUNDANCY_DISPLAY,
)


def render_sidebar() -> CalculatorInputs:
    """Render all sidebar controls and return a populated CalculatorInputs."""

    # --- Power & Load ---
    st.sidebar.subheader("⚡ Power & Load")
    it_load_kw = st.sidebar.slider(
        "Total IT Load (kW)",
        min_value=50,
        max_value=20_000,
        value=1000,
        step=50,
        help="Total power consumed by IT equipment (servers, storage, networking)",
    )

    # --- Rack Density ---
    kw_per_rack = st.sidebar.slider(
        "Power per Rack (kW/rack)",
        min_value=1.0,
        max_value=20.0,
        value=5.0,
        step=0.5,
        help="Average power per rack. Low (2-3) = sparse. High (10-20) = dense/HPC/AI.",
    )

    # --- Architecture ---
    st.sidebar.subheader("🏗️ Architecture")
    redundancy_options = list(RedundancyLevel)
    redundancy_labels = [REDUNDANCY_DISPLAY[r] for r in redundancy_options]
    redundancy_idx = st.sidebar.radio(
        "Redundancy Level",
        range(len(redundancy_options)),
        format_func=lambda i: redundancy_labels[i],
        index=1,  # Default N+1
        help="N=no redundancy, N+1=one spare, 2N=full parallel paths",
    )
    redundancy = redundancy_options[redundancy_idx]

    # --- Cooling Architecture ---
    cooling_options = list(CoolingArchitecture)
    cooling_labels = [COOLING_ARCHITECTURE[c]["display_name"] for c in cooling_options]
    cooling_idx = st.sidebar.selectbox(
        "Cooling Architecture",
        range(len(cooling_options)),
        format_func=lambda i: cooling_labels[i],
        index=1,  # Default: Room CRAH + CW
    )
    cooling = cooling_options[cooling_idx]

    # --- Containment ---
    containment_options = list(ContainmentType)
    containment_labels = ["None", "Hot Aisle", "Cold Aisle"]
    containment_idx = st.sidebar.selectbox(
        "Airflow Containment",
        range(len(containment_options)),
        format_func=lambda i: containment_labels[i],
        index=1,
    )
    containment = containment_options[containment_idx]

    # --- Power Distribution ---
    power_options = list(PowerDistribution)
    power_labels = [POWER_DISTRIBUTION[p]["display_name"] for p in power_options]
    power_idx = st.sidebar.selectbox(
        "Distribution Topology",
        range(len(power_options)),
        format_func=lambda i: power_labels[i],
        index=2,  # Default: RPP
    )
    power_dist = power_options[power_idx]

    # --- Site Options ---
    st.sidebar.subheader("📍 Site Options")
    include_shell = st.sidebar.checkbox("Building Shell (Core & Shell)", value=True)
    include_floor = st.sidebar.checkbox("Raised Floor", value=True)

    # --- Location ---
    location_factor = st.sidebar.slider(
        "Location Cost Factor",
        min_value=0.7,
        max_value=1.5,
        value=1.0,
        step=0.05,
        help="0.7 = low-cost region, 1.0 = US average, 1.3+ = high-cost metro",
    )

    return CalculatorInputs(
        it_load_kw=it_load_kw,
        kw_per_rack=kw_per_rack,
        redundancy=redundancy,
        cooling=cooling,
        power_dist=power_dist,
        containment=containment,
        include_building_shell=include_shell,
        include_raised_floor=include_floor,
        location_factor=location_factor,
    )
