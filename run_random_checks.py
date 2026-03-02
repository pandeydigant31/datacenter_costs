"""
Generate a comprehensive table of cost calculator outputs across many
input combinations, varying one parameter at a time from a baseline,
plus some random multi-parameter combos.

Output: a clear table the user can use to spot-check against the
Schneider Electric online calculator.
"""

from dccc.config import (
    CalculatorInputs,
    RedundancyLevel as R,
    CoolingArchitecture as C,
    PowerDistribution as P,
    ContainmentType as CT,
)
from dccc.model.calculator import CostCalculator

calc = CostCalculator()


def run(label, **overrides):
    defaults = dict(
        it_load_kw=1000,
        kw_per_rack=5.0,
        redundancy=R.N_PLUS_1,
        cooling=C.ROOM_CRAH_CW,
        power_dist=P.RPP,
        containment=CT.HOT_AISLE,
        include_building_shell=True,
        include_raised_floor=True,
        location_factor=1.0,
    )
    defaults.update(overrides)
    inp = CalculatorInputs(**defaults)
    res = calc.calculate(inp)
    cats = res.by_category()
    total = res.total_cost
    return {
        "label": label,
        "it_load_kw": defaults["it_load_kw"],
        "kw_per_rack": defaults["kw_per_rack"],
        "redundancy": defaults["redundancy"].value,
        "cooling": defaults["cooling"].value,
        "power_dist": defaults["power_dist"].value,
        "containment": defaults["containment"].value,
        "shell": "Yes" if defaults["include_building_shell"] else "No",
        "floor": "Yes" if defaults["include_raised_floor"] else "No",
        "location": defaults["location_factor"],
        "total": total,
        "per_watt": res.cost_per_watt,
        "racks": res.derived["num_racks"],
        "power_pct": cats.get("power", 0) / total * 100 if total else 0,
        "cooling_pct": cats.get("cooling", 0) / total * 100 if total else 0,
        "infra_pct": cats.get("infrastructure", 0) / total * 100 if total else 0,
    }


scenarios = []

# ── SWEEP: IT Load (capacity) ──────────────────────────────────────────
for kw in [50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]:
    scenarios.append(run(f"Load={kw}kW", it_load_kw=kw))

# ── SWEEP: Density (kW/rack) ──────────────────────────────────────────
for d in [3, 5, 8, 10, 15, 20, 25]:
    scenarios.append(run(f"Density={d}kW/rack", kw_per_rack=d))

# ── SWEEP: Redundancy ─────────────────────────────────────────────────
for r in [R.N, R.N_PLUS_1, R.TWO_N, R.TWO_N_PLUS_1]:
    scenarios.append(run(f"Redund={r.value}", redundancy=r))

# ── SWEEP: Cooling Architecture ───────────────────────────────────────
for c in [C.ROOM_CRAC_DX, C.ROOM_CRAH_CW, C.IN_ROW_CW, C.INDIRECT_AIR, C.CW_ECONOMIZER]:
    scenarios.append(run(f"Cool={c.value}", cooling=c))

# ── SWEEP: Power Distribution ────────────────────────────────────────
for p in [P.PANELBOARDS, P.BUSWAY, P.RPP, P.RACK_PDU]:
    scenarios.append(run(f"PwrDist={p.value}", power_dist=p))

# ── SWEEP: Containment ───────────────────────────────────────────────
for ct in [CT.NONE, CT.HOT_AISLE, CT.COLD_AISLE]:
    scenarios.append(run(f"Contain={ct.value}", containment=ct))

# ── SWEEP: Building Shell toggle ─────────────────────────────────────
scenarios.append(run("Shell=Yes", include_building_shell=True))
scenarios.append(run("Shell=No", include_building_shell=False))

# ── SWEEP: Raised Floor toggle ───────────────────────────────────────
scenarios.append(run("Floor=Yes", include_raised_floor=True))
scenarios.append(run("Floor=No", include_raised_floor=False))

# ── SWEEP: Location Factor ───────────────────────────────────────────
for loc in [0.7, 0.85, 1.0, 1.15, 1.3, 1.5]:
    scenarios.append(run(f"Location={loc}", location_factor=loc))

# ── MIXED: Realistic combos ──────────────────────────────────────────
mixed = [
    ("Small DX N",        dict(it_load_kw=100,  kw_per_rack=3,  redundancy=R.N,          cooling=C.ROOM_CRAC_DX,  power_dist=P.PANELBOARDS, containment=CT.NONE)),
    ("Med CW+Econ N+1",   dict(it_load_kw=500,  kw_per_rack=5,  redundancy=R.N_PLUS_1,   cooling=C.CW_ECONOMIZER, power_dist=P.RPP,         containment=CT.HOT_AISLE)),
    ("1MW InRow 2N",       dict(it_load_kw=1000, kw_per_rack=8,  redundancy=R.TWO_N,      cooling=C.IN_ROW_CW,     power_dist=P.BUSWAY,      containment=CT.COLD_AISLE)),
    ("2MW Indirect N+1",   dict(it_load_kw=2000, kw_per_rack=10, redundancy=R.N_PLUS_1,   cooling=C.INDIRECT_AIR,  power_dist=P.BUSWAY,      containment=CT.HOT_AISLE)),
    ("5MW DX 2N+1",        dict(it_load_kw=5000, kw_per_rack=5,  redundancy=R.TWO_N_PLUS_1, cooling=C.ROOM_CRAC_DX, power_dist=P.RPP,        containment=CT.HOT_AISLE)),
    ("10MW NoShell Indir",  dict(it_load_kw=10000, kw_per_rack=15, redundancy=R.N_PLUS_1,  cooling=C.INDIRECT_AIR,  power_dist=P.BUSWAY,      containment=CT.HOT_AISLE, include_building_shell=False, include_raised_floor=False)),
    ("20MW Hyper NoShell",  dict(it_load_kw=20000, kw_per_rack=20, redundancy=R.N_PLUS_1,  cooling=C.INDIRECT_AIR,  power_dist=P.BUSWAY,      containment=CT.HOT_AISLE, include_building_shell=False, include_raised_floor=False)),
    ("500kW EU (1.3)",      dict(it_load_kw=500,  kw_per_rack=5,  redundancy=R.N_PLUS_1,   cooling=C.ROOM_CRAH_CW,  power_dist=P.RPP,         containment=CT.HOT_AISLE, location_factor=1.3)),
    ("1MW Asia (0.7)",      dict(it_load_kw=1000, kw_per_rack=5,  redundancy=R.N_PLUS_1,   cooling=C.ROOM_CRAH_CW,  power_dist=P.RPP,         containment=CT.HOT_AISLE, location_factor=0.7)),
    ("200kW Edge N",        dict(it_load_kw=200,  kw_per_rack=5,  redundancy=R.N,          cooling=C.ROOM_CRAC_DX,  power_dist=P.PANELBOARDS, containment=CT.NONE, include_building_shell=True, include_raised_floor=True)),
    ("1MW ColdAisle PDU",   dict(it_load_kw=1000, kw_per_rack=10, redundancy=R.N_PLUS_1,   cooling=C.ROOM_CRAH_CW,  power_dist=P.RACK_PDU,    containment=CT.COLD_AISLE)),
    ("3MW 2N CW+Econ",      dict(it_load_kw=3000, kw_per_rack=8,  redundancy=R.TWO_N,      cooling=C.CW_ECONOMIZER, power_dist=P.BUSWAY,      containment=CT.HOT_AISLE)),
]
for label, kw in mixed:
    scenarios.append(run(f"Mix: {label}", **kw))


# ── PRINT TABLE ──────────────────────────────────────────────────────

header = (
    f"{'#':>3}  {'Scenario':<28} {'Load':>7} {'kW/R':>5} {'Redund':>5} "
    f"{'Cooling':<16} {'PwrDist':<13} {'Cont':<11} {'Sh':>2} {'Fl':>2} {'Loc':>4} "
    f"{'Total Cost':>14} {'$/W':>7}  {'Pwr%':>5} {'Cool%':>5} {'Infra%':>6}"
)
sep = "─" * len(header)

print()
print(sep)
print(f"  REPLICA CALCULATOR — COMPREHENSIVE PARAMETER SWEEP ({len(scenarios)} scenarios)")
print(f"  Baseline: 1 MW, 5 kW/rack, N+1, Room CRAH+CW, RPP, Hot Aisle, Shell+Floor, US (1.0)")
print(f"  Each sweep section varies ONE parameter from baseline; Mixed section varies multiple.")
print(sep)
print()
print(header)
print("─" * len(header))

section_labels = {
    0: "── IT Load Sweep ──",
    9: "── Density Sweep ──",
    16: "── Redundancy Sweep ──",
    20: "── Cooling Architecture Sweep ──",
    25: "── Power Distribution Sweep ──",
    29: "── Containment Sweep ──",
    32: "── Building Shell Toggle ──",
    34: "── Raised Floor Toggle ──",
    36: "── Location Factor Sweep ──",
    42: "── Mixed Realistic Combos ──",
}

# Shorten enum values for display
def short_cool(v):
    return {
        "room_crac_dx": "CRAC-DX",
        "room_crah_chilled_water": "CRAH-CW",
        "in_row_chilled_water": "InRow-CW",
        "indirect_air_economizer": "Indirect",
        "chilled_water_economizer": "CW+Econ",
    }.get(v, v[:14])

def short_pwr(v):
    return {
        "panelboards": "Panelboard",
        "busway": "Busway",
        "rpp": "RPP",
        "rack_pdu": "Rack PDU",
    }.get(v, v[:12])

def short_cont(v):
    return {"none": "None", "hot_aisle": "Hot Aisle", "cold_aisle": "Cold Aisle"}.get(v, v[:10])

for i, s in enumerate(scenarios):
    if i in section_labels:
        print(f"\n  {section_labels[i]}")

    line = (
        f"{i+1:>3}  {s['label']:<28} "
        f"{s['it_load_kw']:>6}k {s['kw_per_rack']:>4.0f}  {s['redundancy']:>5} "
        f"{short_cool(s['cooling']):<16} {short_pwr(s['power_dist']):<13} {short_cont(s['containment']):<11} "
        f"{s['shell']:>2} {s['floor']:>2} {s['location']:>4.1f} "
        f"${s['total']:>12,.0f} ${s['per_watt']:>5.2f}  "
        f"{s['power_pct']:>5.1f} {s['cooling_pct']:>5.1f} {s['infra_pct']:>5.1f}%"
    )
    print(line)

print()
print("─" * len(header))
print(f"  SE Calculator Reference column: enter these same inputs into the Schneider Electric")
print(f"  Capital Cost Calculator at:")
print(f"  https://www.se.com/ww/en/work/solutions/system/s1/data-center-and-network-systems/trade-off-tools/data-center-capital-cost-calculator/")
print(f"  and compare the Total Cost and $/W outputs.")
print("─" * len(header))
