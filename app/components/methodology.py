"""Educational methodology section — the heart of the 'education first' design."""

from __future__ import annotations

import math
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from dccc.config import (
    BASE_COSTS,
    CAPACITY_EXPONENTS,
    DENSITY_SLOPES,
    REDUNDANCY_MULTIPLIERS,
    COOLING_ARCHITECTURE,
    POWER_DISTRIBUTION,
    CONTAINMENT,
    REFERENCE_CAPACITY_KW,
    REFERENCE_DENSITY_KW,
    SQFT_PER_RACK,
    BUILDING_SQFT_MULTIPLIER,
    DEFAULT_COOLING_FACTOR,
    CHART_BG,
    CHART_GRID_COLOR,
    CHART_TEXT_COLOR,
    CalculatorResult,
    RedundancyLevel,
    CoolingArchitecture,
)
from dccc.model.multipliers import capacity_multiplier, density_multiplier


def _dark_layout(**overrides) -> dict:
    """Shared dark-theme layout settings for methodology charts."""
    base = dict(
        template="plotly_dark",
        paper_bgcolor=CHART_BG,
        plot_bgcolor=CHART_BG,
        font=dict(family="monospace", color=CHART_TEXT_COLOR, size=12),
        margin=dict(t=50, b=20, l=20, r=20),
        height=350,
        xaxis=dict(gridcolor=CHART_GRID_COLOR, zerolinecolor=CHART_GRID_COLOR),
        yaxis=dict(gridcolor=CHART_GRID_COLOR, zerolinecolor=CHART_GRID_COLOR),
    )
    base.update(overrides)
    return base


def render_methodology(result: CalculatorResult) -> None:
    """Render the full educational methodology section."""

    st.header("How This Calculator Works")
    st.markdown("""
This calculator replicates the methodology used by
[Schneider Electric's Data Center Capital Cost Calculator](https://www.se.com/ww/en/work/solutions/system/s1/data-center-and-network-systems/trade-off-tools/data-center-capital-cost-calculator/).
Every formula and coefficient is shown below so you can understand exactly
how each number is computed.
""")

    # --- 1. Core Formula ---
    st.subheader("1. The Core Formula")
    st.markdown("""
For each of the 18 subsystems (UPS, generators, chillers, racks, etc.),
the cost is computed as:
""")
    st.latex(r"""
\text{Material}_i = \text{BaseRate}_i \times \text{SizingFactor}_i
    \times \text{CapacityMult}_i
    \times \text{DensityMult}_i
    \times \text{RedundancyMult}_i
    \times \text{LocationFactor}
""")
    st.latex(r"""
\text{Installation}_i = \text{Material}_i \times \text{InstallFraction}_i
    \times \text{RedundancyMult}^{\text{install}}_i
""")
    st.latex(r"""
\text{Engineering}_i = \text{Material}_i \times \text{EngineeringFraction}_i
    \times \text{RedundancyMult}^{\text{eng}}_i
""")
    st.markdown("""
The **total cost** is the sum across all subsystems:
$$\\text{Total} = \\sum_{i} (\\text{Material}_i + \\text{Installation}_i + \\text{Engineering}_i)$$
""")

    # --- 2. Sizing Factors ---
    st.subheader("2. Sizing Factors")
    st.markdown(f"""
The **sizing factor** translates your IT load into the physical quantity
each subsystem is priced in:

| Unit Type | Sizing Factor | Example |
|-----------|--------------|---------|
| `per_watt` | IT load in watts | UPS: 1,000 kW = 1,000,000 W |
| `per_watt_cooling` | Cooling load = IT load x {DEFAULT_COOLING_FACTOR} | Chillers: 800 kW for 1 MW IT |
| `per_rack` | Number of racks = IT load / kW per rack | At 5 kW/rack: 200 racks |
| `per_sqft` | White space = racks x {SQFT_PER_RACK} sqft/rack | 200 racks = 5,400 sqft |
| `per_sqft_building` | Building area = white space x {BUILDING_SQFT_MULTIPLIER} | 5,400 x 2.5 = 13,500 sqft |
| `fixed` | 1 (constant regardless of size) | Security: $50,000 |

**Your data center**: {result.derived['num_racks']:.0f} racks,
{result.derived['white_space_sqft']:,.0f} sqft white space,
{result.derived['cooling_load_kw']:,.0f} kW cooling load.
""")

    # --- 3. Capacity Multiplier ---
    st.subheader("3. Capacity Multiplier (Economies of Scale)")
    st.markdown(r"""
Larger facilities cost less per watt because of bulk purchasing, shared
engineering, and amortized fixed costs.  The multiplier follows a
**power law**:

$$\text{CapacityMult} = \left(\frac{\text{IT Load (kW)}}{1000}\right)^{\text{exponent}}$$

The exponent is **negative**, so larger facilities get a multiplier < 1
(cheaper) and smaller ones get > 1 (more expensive).
""")

    # Plot capacity curves for key subsystems
    loads = np.linspace(50, 20000, 200)
    fig_cap = go.Figure()
    for sub, label in [("ups", "UPS"), ("chiller", "Chiller"), ("racks", "Racks"), ("building_shell", "Building")]:
        mults = [capacity_multiplier(kw, sub) for kw in loads]
        fig_cap.add_trace(go.Scatter(
            x=loads, y=mults, mode="lines", name=f"{label} (exp={CAPACITY_EXPONENTS[sub]})",
        ))
    fig_cap.add_hline(y=1.0, line_dash="dash", line_color="#4b5563", annotation_text="Reference (1 MW)")
    fig_cap.add_vline(x=result.inputs.it_load_kw, line_dash="dot", line_color="#f87171",
                      annotation_text=f"Your load: {result.inputs.it_load_kw} kW")
    fig_cap.update_layout(**_dark_layout(
        title=dict(text="Capacity Multiplier vs IT Load", font=dict(size=14)),
        xaxis_title="IT Load (kW)", yaxis_title="Multiplier",
    ))
    st.plotly_chart(fig_cap, use_container_width=True)

    # --- 4. Density Multiplier ---
    st.subheader("4. Density Multiplier (kW/rack Effects)")
    st.markdown(r"""
Power density affects different subsystems in opposite directions:
- **Infrastructure** (racks, floor, cabling) costs **less** at high density
  because fewer racks are needed
- **Cooling** costs **more** at high density because heat is concentrated

$$\text{DensityMult} = \max\!\left(0.5,\; 1.0 + \text{slope} \times (kW/rack - 5.0)\right)$$
""")

    densities = np.linspace(1, 20, 100)
    fig_den = go.Figure()
    for sub, label in [("racks", "Racks"), ("raised_floor", "Raised Floor"), ("crac_crah", "CRAC/CRAH"), ("chiller", "Chiller")]:
        mults = [density_multiplier(d, sub) for d in densities]
        fig_den.add_trace(go.Scatter(
            x=densities, y=mults, mode="lines",
            name=f"{label} (slope={DENSITY_SLOPES[sub]:+.2f})",
        ))
    fig_den.add_hline(y=1.0, line_dash="dash", line_color="#4b5563", annotation_text="Reference (5 kW/rack)")
    fig_den.add_vline(x=result.inputs.kw_per_rack, line_dash="dot", line_color="#f87171",
                      annotation_text=f"Your density: {result.inputs.kw_per_rack} kW/rack")
    fig_den.update_layout(**_dark_layout(
        title=dict(text="Density Multiplier vs kW/rack", font=dict(size=14)),
        xaxis_title="Power Density (kW/rack)", yaxis_title="Multiplier",
    ))
    st.plotly_chart(fig_den, use_container_width=True)

    # --- 5. Redundancy ---
    st.subheader("5. Redundancy Multipliers")
    st.markdown("""
Redundancy has **different effects on different cost types**:
- **Material**: Nearly doubles for 2N (you buy two of everything)
- **Installation**: Increases but less than 2x (shared trenching, shared pads)
- **Engineering**: Modest increase (one design covers both paths)

Infrastructure items like racks and raised floor are **unaffected** by redundancy —
you don't duplicate racks just because you have 2N power.
""")

    # Table of redundancy multipliers for key subsystems
    rows = []
    for sub in ["ups", "generator", "chiller", "crac_crah", "cabling", "racks"]:
        for level in RedundancyLevel:
            mat, inst, eng = REDUNDANCY_MULTIPLIERS[sub][level]
            rows.append({
                "Subsystem": BASE_COSTS[sub]["display_name"],
                "Level": level.value,
                "Material": f"{mat:.2f}x",
                "Installation": f"{inst:.2f}x",
                "Engineering": f"{eng:.2f}x",
            })
    df_red = pd.DataFrame(rows)
    st.dataframe(df_red, hide_index=True, use_container_width=True)

    # --- 6. Worked Example ---
    st.subheader("6. Worked Example: UPS Cost")
    if result.subsystems:
        ups = next((s for s in result.subsystems if s.name == "ups"), result.subsystems[0])
        inp = result.inputs
        st.markdown(f"""
Let's trace through the UPS calculation for your inputs:

| Step | Value |
|------|-------|
| Base rate | ${ups.base_rate:.2f}/W |
| Sizing factor | {ups.sizing_quantity:,.0f} W (= {inp.it_load_kw:,.0f} kW x 1000) |
| Raw material | ${ups.base_rate:.2f} x {ups.sizing_quantity:,.0f} = **${ups.base_rate * ups.sizing_quantity:,.0f}** |
| Capacity multiplier | {ups.capacity_mult:.4f} (at {inp.it_load_kw:,.0f} kW) |
| Density multiplier | {ups.density_mult:.4f} (at {inp.kw_per_rack} kW/rack) |
| Redundancy multiplier (material) | {ups.redundancy_mult_material:.2f}x ({inp.redundancy.value}) |
| **Material cost** | **${ups.material_cost:,.0f}** |
| Installation (25% of material x redundancy) | ${ups.installation_cost:,.0f} |
| Engineering (8% of material x redundancy) | ${ups.engineering_cost:,.0f} |
| **UPS Total** | **${ups.total_cost:,.0f}** (${ups.total_cost / (inp.it_load_kw * 1000):.3f}/W) |
""")

    # --- 7. Base Rate Table ---
    st.subheader("7. All Base Rates (Coefficient Table)")
    st.markdown("""
These are the base costs for each subsystem at reference conditions
(1 MW, 5 kW/rack, N redundancy). Every number is tunable.
""")
    rows = []
    for name, cfg in BASE_COSTS.items():
        rows.append({
            "Subsystem": cfg["display_name"],
            "Category": cfg["category"].title(),
            "Base Rate": cfg["base_rate"],
            "Unit": cfg["unit"],
            "Install %": f"{cfg['install_fraction']:.0%}",
            "Eng %": f"{cfg['engineering_fraction']:.0%}",
            "Cap Exponent": CAPACITY_EXPONENTS.get(name, "—"),
            "Density Slope": DENSITY_SLOPES.get(name, "—"),
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    # --- 8. Sources ---
    st.subheader("8. Sources & Limitations")
    st.markdown("""
**This is a rough-order-of-magnitude model (+/- 20%)**, consistent with
the accuracy Schneider Electric claims for their own calculator.

**Coefficient sources:**
- Industry consensus on total $/W by tier (Turner & Townsend, Cushman & Wakefield)
- Schneider Electric blog posts describing their multiplier methodology
- Subsystem cost proportions from industry surveys (Power ~35-45%, Cooling ~12-25%)
- Reference benchmarks: $7-10/W for Tier III, $12-18/W for Tier IV

**What this model does NOT capture:**
- Actual vendor pricing for specific equipment
- Detailed site-specific conditions (soil, permitting, utility availability)
- Time-value of money or construction schedule effects
- IT equipment costs (servers, storage, networking)
- Operating expenses (power bills, staffing, maintenance)

All coefficients are in `dccc/config.py` and can be tuned as better data
becomes available.
""")
