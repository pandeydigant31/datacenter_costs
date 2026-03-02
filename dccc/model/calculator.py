"""
Top-level CostCalculator that orchestrates all subsystem cost models.

Usage
-----
    from dccc import CostCalculator, CalculatorInputs

    inputs = CalculatorInputs(it_load_kw=1000, kw_per_rack=5)
    result = CostCalculator().calculate(inputs)

    print(f"Total: {result.total_cost:,.0f}")
    print(f"$/W:   {result.cost_per_watt:.2f}")
"""

from __future__ import annotations

from dccc.config import BASE_COSTS, CalculatorInputs, CalculatorResult
from dccc.model.subsystems import compute_subsystem
from dccc.utils import compute_derived


class CostCalculator:
    """Data Center Capital Cost Calculator."""

    def __init__(self) -> None:
        self._subsystem_names = list(BASE_COSTS.keys())

    def calculate(self, inputs: CalculatorInputs) -> CalculatorResult:
        """Run the full cost calculation.

        Steps:
            1. Compute derived quantities (racks, floor area, cooling load)
            2. For each subsystem, compute cost = base × sizing × multipliers
            3. Architecture adjustments applied inside each subsystem
            4. Assemble CalculatorResult
        """
        derived = compute_derived(inputs.it_load_kw, inputs.kw_per_rack)
        subsystems = []

        for name in self._subsystem_names:
            result = compute_subsystem(name, inputs, derived)
            if result is not None:
                subsystems.append(result)

        return CalculatorResult(
            inputs=inputs,
            subsystems=subsystems,
            derived=derived,
        )
