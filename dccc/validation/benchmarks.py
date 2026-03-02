"""
Benchmark scenarios for validating the cost model.

Each scenario defines inputs and an expected $/W range based on
industry data.  The calculator's output must fall within these bounds
for the model to be considered calibrated.

Sources:
    - SE calculator reference: ~$8.50/W for 1 MW Tier III
    - Industry consensus: $7-10/W Tier III, $12-18/W Tier IV
    - Containerized P+C only: ~$1.8-3.5/W
    - Small facilities: $10-16/W (fixed costs dominate)
    - Hyperscale (no shell): $4-7/W
"""

from __future__ import annotations

from dccc.config import (
    CalculatorInputs,
    RedundancyLevel as R,
    CoolingArchitecture as C,
    ContainmentType as CT,
)

BENCHMARKS = [
    {
        "name": "Small Tier I (100 kW, N)",
        "inputs": CalculatorInputs(
            it_load_kw=100,
            kw_per_rack=3,
            redundancy=R.N,
            containment=CT.HOT_AISLE,
        ),
        "expected_cost_per_watt": (10.0, 18.0),
        "notes": "Fixed costs (security, engineering) dominate at small scale",
    },
    {
        "name": "Medium Tier II (500 kW, N+1)",
        "inputs": CalculatorInputs(
            it_load_kw=500,
            kw_per_rack=5,
            redundancy=R.N_PLUS_1,
            containment=CT.HOT_AISLE,
        ),
        "expected_cost_per_watt": (8.0, 13.0),
    },
    {
        "name": "Standard Tier III (1 MW, N+1)",
        "inputs": CalculatorInputs(
            it_load_kw=1000,
            kw_per_rack=5,
            redundancy=R.N_PLUS_1,
            containment=CT.HOT_AISLE,
        ),
        "expected_cost_per_watt": (7.0, 11.0),
        "notes": "The SE calculator reference point — target ~$8.50/W",
    },
    {
        "name": "Large Tier III (5 MW, N+1)",
        "inputs": CalculatorInputs(
            it_load_kw=5000,
            kw_per_rack=8,
            redundancy=R.N_PLUS_1,
            containment=CT.HOT_AISLE,
        ),
        "expected_cost_per_watt": (5.0, 9.0),
    },
    {
        "name": "Hyperscale (10 MW, N+1, no shell)",
        "inputs": CalculatorInputs(
            it_load_kw=10000,
            kw_per_rack=10,
            redundancy=R.N_PLUS_1,
            include_building_shell=False,
            containment=CT.HOT_AISLE,
        ),
        "expected_cost_per_watt": (3.5, 7.0),
    },
    {
        "name": "Tier IV (1 MW, 2N+1)",
        "inputs": CalculatorInputs(
            it_load_kw=1000,
            kw_per_rack=5,
            redundancy=R.TWO_N_PLUS_1,
            containment=CT.HOT_AISLE,
        ),
        "expected_cost_per_watt": (11.0, 20.0),
        "notes": "Tier IV typically 25-40%+ more than Tier III",
    },
    {
        "name": "No Shell/Floor (containerized-like)",
        "inputs": CalculatorInputs(
            it_load_kw=500,
            kw_per_rack=8,
            redundancy=R.N_PLUS_1,
            include_building_shell=False,
            include_raised_floor=False,
            containment=CT.NONE,
        ),
        "expected_cost_per_watt": (4.0, 8.0),
        "check_power_cooling_only": True,
        "expected_power_cooling_per_watt": (2.0, 6.0),
        "notes": "Without shell/floor/containment. P+C only ≈ $2-4/W.",
    },
]
