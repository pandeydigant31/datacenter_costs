#!/usr/bin/env python3
"""
Run 5 datacenter cost scenarios through the DCCC calculator and print
a detailed tabular comparison.
"""

from dccc.config import (
    CalculatorInputs,
    RedundancyLevel,
    CoolingArchitecture,
    PowerDistribution,
    ContainmentType,
)
from dccc.model.calculator import CostCalculator

# -----------------------------------------------------------------------
# Define scenarios
# -----------------------------------------------------------------------
scenarios = {
    "1. Default/Reference (1 MW)": CalculatorInputs(
        it_load_kw=1000,
        kw_per_rack=5.0,
        redundancy=RedundancyLevel.N_PLUS_1,
        cooling=CoolingArchitecture.ROOM_CRAH_CW,
        power_dist=PowerDistribution.RPP,
        containment=ContainmentType.HOT_AISLE,
        include_building_shell=True,
        include_raised_floor=True,
        location_factor=1.0,
    ),
    "2. Small Tier I (100 kW)": CalculatorInputs(
        it_load_kw=100,
        kw_per_rack=3.0,
        redundancy=RedundancyLevel.N,
        cooling=CoolingArchitecture.ROOM_CRAC_DX,
        power_dist=PowerDistribution.PANELBOARDS,
        containment=ContainmentType.NONE,
        include_building_shell=True,
        include_raised_floor=True,
        location_factor=1.0,
    ),
    "3. Large Tier III (5 MW)": CalculatorInputs(
        it_load_kw=5000,
        kw_per_rack=8.0,
        redundancy=RedundancyLevel.N_PLUS_1,
        cooling=CoolingArchitecture.CW_ECONOMIZER,
        power_dist=PowerDistribution.BUSWAY,
        containment=ContainmentType.HOT_AISLE,
        include_building_shell=True,
        include_raised_floor=True,
        location_factor=1.0,
    ),
    "4. Tier IV (1 MW, 2N+1)": CalculatorInputs(
        it_load_kw=1000,
        kw_per_rack=5.0,
        redundancy=RedundancyLevel.TWO_N_PLUS_1,
        cooling=CoolingArchitecture.ROOM_CRAH_CW,
        power_dist=PowerDistribution.RPP,
        containment=ContainmentType.HOT_AISLE,
        include_building_shell=True,
        include_raised_floor=True,
        location_factor=1.0,
    ),
    "5. Hyperscale (10 MW, no shell)": CalculatorInputs(
        it_load_kw=10000,
        kw_per_rack=15.0,
        redundancy=RedundancyLevel.N_PLUS_1,
        cooling=CoolingArchitecture.INDIRECT_AIR,
        power_dist=PowerDistribution.BUSWAY,
        containment=ContainmentType.HOT_AISLE,
        include_building_shell=False,
        include_raised_floor=False,
        location_factor=1.0,
    ),
}

calc = CostCalculator()

# -----------------------------------------------------------------------
# Helper formatters
# -----------------------------------------------------------------------

def fmt(val):
    """Dollar format with commas."""
    return f"${val:,.0f}"

def pct(part, total):
    """Percentage string."""
    if total == 0:
        return "0.0%"
    return f"{part / total * 100:.1f}%"

SEP = "=" * 100

# -----------------------------------------------------------------------
# Run each scenario and print
# -----------------------------------------------------------------------
all_results = {}
for label, inputs in scenarios.items():
    result = calc.calculate(inputs)
    all_results[label] = result

    print(SEP)
    print(f"  SCENARIO: {label}")
    print(SEP)

    # --- Inputs summary ---
    print(f"  IT Load:          {inputs.it_load_kw:,.0f} kW ({inputs.it_load_kw/1000:.1f} MW)")
    print(f"  kW/Rack:          {inputs.kw_per_rack}")
    print(f"  Redundancy:       {inputs.redundancy.value}")
    print(f"  Cooling:          {inputs.cooling.value}")
    print(f"  Power Dist:       {inputs.power_dist.value}")
    print(f"  Containment:      {inputs.containment.value}")
    print(f"  Building Shell:   {'Yes' if inputs.include_building_shell else 'No'}")
    print(f"  Raised Floor:     {'Yes' if inputs.include_raised_floor else 'No'}")
    print(f"  Location Factor:  {inputs.location_factor}")
    print()

    # --- Top-line results ---
    print(f"  TOTAL COST:       {fmt(result.total_cost)}")
    print(f"  COST PER WATT:    ${result.cost_per_watt:.2f}/W")
    print(f"  Number of Racks:  {result.derived['num_racks']}")
    print(f"  White Space:      {result.derived['white_space_sqft']:,.0f} sqft")
    print(f"  Building Total:   {result.derived['total_building_sqft']:,.0f} sqft")
    print(f"  Cooling Load:     {result.derived['cooling_load_kw']:,.0f} kW")
    print()

    # --- Cost by category ---
    cats = result.by_category()
    total = result.total_cost
    print("  COST BY CATEGORY")
    print(f"  {'Category':<20} {'Cost':>15} {'% of Total':>12}")
    print(f"  {'-'*20} {'-'*15} {'-'*12}")
    for cat in ["power", "cooling", "infrastructure"]:
        val = cats.get(cat, 0)
        print(f"  {cat.title():<20} {fmt(val):>15} {pct(val, total):>12}")
    print(f"  {'TOTAL':<20} {fmt(total):>15} {'100.0%':>12}")
    print()

    # --- Cost by type ---
    types = result.by_cost_type()
    print("  COST BY TYPE")
    print(f"  {'Type':<20} {'Cost':>15} {'% of Total':>12}")
    print(f"  {'-'*20} {'-'*15} {'-'*12}")
    for t in ["material", "installation", "engineering"]:
        val = types[t]
        print(f"  {t.title():<20} {fmt(val):>15} {pct(val, total):>12}")
    print(f"  {'TOTAL':<20} {fmt(total):>15} {'100.0%':>12}")
    print()

    # --- Subsystem detail ---
    print("  SUBSYSTEM DETAIL")
    hdr = f"  {'Subsystem':<25} {'Category':<16} {'Material':>13} {'Install':>13} {'Engg':>13} {'Total':>14} {'% Tot':>7}"
    print(hdr)
    print(f"  {'-'*25} {'-'*16} {'-'*13} {'-'*13} {'-'*13} {'-'*14} {'-'*7}")
    for s in result.subsystems:
        print(
            f"  {s.display_name:<25} {s.category.title():<16} "
            f"{fmt(s.material_cost):>13} {fmt(s.installation_cost):>13} "
            f"{fmt(s.engineering_cost):>13} {fmt(s.total_cost):>14} "
            f"{pct(s.total_cost, total):>7}"
        )
    print(
        f"  {'TOTAL':<25} {'':<16} "
        f"{fmt(types['material']):>13} {fmt(types['installation']):>13} "
        f"{fmt(types['engineering']):>13} {fmt(total):>14} {'100.0%':>7}"
    )
    print()
    print()


# -----------------------------------------------------------------------
# Cross-scenario comparison table
# -----------------------------------------------------------------------
print(SEP)
print("  CROSS-SCENARIO COMPARISON")
print(SEP)
print()

# Header
labels = list(all_results.keys())
short_labels = [l.split(". ")[1] if ". " in l else l for l in labels]

# Metric rows
metrics = []
for label in labels:
    r = all_results[label]
    cats = r.by_category()
    metrics.append({
        "Total Cost": fmt(r.total_cost),
        "$/W": f"${r.cost_per_watt:.2f}",
        "Racks": str(r.derived["num_racks"]),
        "White Space (sqft)": f"{r.derived['white_space_sqft']:,.0f}",
        "Power ($)": fmt(cats.get("power", 0)),
        "Power (%)": pct(cats.get("power", 0), r.total_cost),
        "Cooling ($)": fmt(cats.get("cooling", 0)),
        "Cooling (%)": pct(cats.get("cooling", 0), r.total_cost),
        "Infrastructure ($)": fmt(cats.get("infrastructure", 0)),
        "Infra (%)": pct(cats.get("infrastructure", 0), r.total_cost),
    })

# Print as a transposed table (metrics as rows, scenarios as columns)
col_w = 24
metric_w = 22
print(f"  {'Metric':<{metric_w}}", end="")
for sl in short_labels:
    # Truncate long labels
    display = sl[:col_w-2]
    print(f" {display:>{col_w}}", end="")
print()
print(f"  {'-'*metric_w}", end="")
for _ in short_labels:
    print(f" {'-'*col_w}", end="")
print()

for metric_name in metrics[0].keys():
    print(f"  {metric_name:<{metric_w}}", end="")
    for i, _ in enumerate(labels):
        val = metrics[i][metric_name]
        print(f" {val:>{col_w}}", end="")
    print()

print()
print("Done.")
