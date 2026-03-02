"""Tests for the full calculator pipeline and benchmark validation."""

from __future__ import annotations

import pytest
from dccc.config import CalculatorInputs, RedundancyLevel, CoolingArchitecture, ContainmentType
from dccc.model.calculator import CostCalculator
from dccc.model.multipliers import (
    capacity_multiplier,
    density_multiplier,
    redundancy_multiplier,
)
from dccc.validation.benchmarks import BENCHMARKS
from dccc.validation.sanity import check_result


@pytest.fixture
def calc():
    return CostCalculator()


# --- Multiplier unit tests ---

class TestCapacityMultiplier:
    def test_reference_point(self):
        """At 1000 kW, multiplier should be 1.0."""
        assert capacity_multiplier(1000, "ups") == pytest.approx(1.0)

    def test_small_is_expensive(self):
        """Small facilities should have multiplier > 1."""
        assert capacity_multiplier(100, "ups") > 1.0

    def test_large_is_cheap(self):
        """Large facilities should have multiplier < 1."""
        assert capacity_multiplier(10000, "ups") < 1.0

    def test_monotonic(self):
        """Multiplier should decrease with increasing load."""
        m1 = capacity_multiplier(100, "chiller")
        m2 = capacity_multiplier(1000, "chiller")
        m3 = capacity_multiplier(10000, "chiller")
        assert m1 > m2 > m3


class TestDensityMultiplier:
    def test_reference_point(self):
        """At 5 kW/rack, multiplier should be 1.0."""
        assert density_multiplier(5.0, "racks") == pytest.approx(1.0)

    def test_racks_cheaper_at_high_density(self):
        """More kW/rack → fewer racks → lower rack cost."""
        assert density_multiplier(15.0, "racks") < 1.0

    def test_cooling_pricier_at_high_density(self):
        """Concentrated heat → more expensive cooling."""
        assert density_multiplier(15.0, "crac_crah") > 1.0

    def test_ups_unaffected(self):
        """UPS is sized by total kW, not density."""
        assert density_multiplier(1.0, "ups") == pytest.approx(1.0)
        assert density_multiplier(20.0, "ups") == pytest.approx(1.0)

    def test_floor_clamp(self):
        """Multiplier should never go below 0.5."""
        m = density_multiplier(20.0, "racks")
        assert m >= 0.5


class TestRedundancyMultiplier:
    def test_n_is_baseline(self):
        """N redundancy should always return 1.0."""
        assert redundancy_multiplier(RedundancyLevel.N, "ups", "material") == 1.0
        assert redundancy_multiplier(RedundancyLevel.N, "ups", "installation") == 1.0

    def test_2n_nearly_doubles_ups_material(self):
        """2N should roughly double UPS material cost."""
        m = redundancy_multiplier(RedundancyLevel.TWO_N, "ups", "material")
        assert 1.8 <= m <= 2.2

    def test_racks_unaffected(self):
        """Racks don't change with redundancy."""
        for level in RedundancyLevel:
            assert redundancy_multiplier(level, "racks", "material") == 1.0

    def test_install_less_than_material(self):
        """Installation multiplier should be less than material for 2N."""
        mat = redundancy_multiplier(RedundancyLevel.TWO_N, "ups", "material")
        inst = redundancy_multiplier(RedundancyLevel.TWO_N, "ups", "installation")
        assert inst < mat


# --- Full calculator tests ---

class TestCalculator:
    def test_produces_result(self, calc):
        inputs = CalculatorInputs(it_load_kw=1000)
        result = calc.calculate(inputs)
        assert result.total_cost > 0
        assert result.cost_per_watt > 0
        assert len(result.subsystems) > 0

    def test_larger_is_cheaper_per_watt(self, calc):
        r1 = calc.calculate(CalculatorInputs(it_load_kw=100))
        r2 = calc.calculate(CalculatorInputs(it_load_kw=1000))
        r3 = calc.calculate(CalculatorInputs(it_load_kw=10000))
        assert r1.cost_per_watt > r2.cost_per_watt > r3.cost_per_watt

    def test_more_redundancy_is_more_expensive(self, calc):
        r_n = calc.calculate(CalculatorInputs(it_load_kw=1000, redundancy=RedundancyLevel.N))
        r_n1 = calc.calculate(CalculatorInputs(it_load_kw=1000, redundancy=RedundancyLevel.N_PLUS_1))
        r_2n = calc.calculate(CalculatorInputs(it_load_kw=1000, redundancy=RedundancyLevel.TWO_N))
        assert r_n.total_cost < r_n1.total_cost < r_2n.total_cost

    def test_no_shell_is_cheaper(self, calc):
        r_with = calc.calculate(CalculatorInputs(it_load_kw=1000, include_building_shell=True))
        r_without = calc.calculate(CalculatorInputs(it_load_kw=1000, include_building_shell=False))
        assert r_without.total_cost < r_with.total_cost

    def test_category_breakdown_sums(self, calc):
        result = calc.calculate(CalculatorInputs(it_load_kw=1000))
        cats = result.by_category()
        assert sum(cats.values()) == pytest.approx(result.total_cost, rel=1e-6)

    def test_cost_type_breakdown_sums(self, calc):
        result = calc.calculate(CalculatorInputs(it_load_kw=1000))
        types = result.by_cost_type()
        assert sum(types.values()) == pytest.approx(result.total_cost, rel=1e-6)

    def test_location_factor_scales(self, calc):
        r_base = calc.calculate(CalculatorInputs(it_load_kw=1000, location_factor=1.0))
        r_high = calc.calculate(CalculatorInputs(it_load_kw=1000, location_factor=1.3))
        # Should be roughly 30% more expensive
        ratio = r_high.total_cost / r_base.total_cost
        assert 1.25 <= ratio <= 1.35

    def test_no_containment_excludes_it(self, calc):
        r_hot = calc.calculate(CalculatorInputs(it_load_kw=1000, containment=ContainmentType.HOT_AISLE))
        r_none = calc.calculate(CalculatorInputs(it_load_kw=1000, containment=ContainmentType.NONE))
        assert r_none.total_cost < r_hot.total_cost


# --- Benchmark validation ---

class TestBenchmarks:
    @pytest.mark.parametrize("benchmark", BENCHMARKS, ids=lambda b: b["name"])
    def test_benchmark_in_range(self, calc, benchmark):
        result = calc.calculate(benchmark["inputs"])
        cpw = result.cost_per_watt
        lo, hi = benchmark["expected_cost_per_watt"]
        assert lo <= cpw <= hi, (
            f"{benchmark['name']}: ${cpw:.2f}/W outside expected ${lo}-${hi}/W"
        )

    def test_reference_sanity(self, calc):
        """The 1 MW reference scenario should pass all sanity checks."""
        result = calc.calculate(CalculatorInputs(it_load_kw=1000))
        warnings = check_result(result)
        assert len(warnings) == 0, f"Sanity warnings: {warnings}"

    def test_tier_iv_more_than_tier_iii(self, calc):
        r3 = calc.calculate(CalculatorInputs(it_load_kw=1000, redundancy=RedundancyLevel.N_PLUS_1))
        r4 = calc.calculate(CalculatorInputs(it_load_kw=1000, redundancy=RedundancyLevel.TWO_N_PLUS_1))
        # Tier IV should be 25-70% more expensive
        ratio = r4.total_cost / r3.total_cost
        assert 1.25 <= ratio <= 1.70, f"Tier IV/III ratio: {ratio:.2f}"
