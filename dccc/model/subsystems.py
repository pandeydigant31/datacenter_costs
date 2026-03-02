"""
Subsystem cost models.

Each subsystem computes: Material + Installation + Engineering costs.

The sizing factor translates the IT load into the appropriate physical
quantity for each subsystem's base rate unit:

    per_watt          → IT load in watts
    per_watt_cooling  → cooling load in watts
    per_rack          → number of racks
    per_sqft          → white-space square footage
    per_sqft_building → total building square footage
    fixed             → 1 (constant cost)
    fixed_plus_per_kw → base + per-kW component
"""

from __future__ import annotations

from dccc.config import (
    BASE_COSTS,
    CalculatorInputs,
    SubsystemResult,
)
from dccc.model.multipliers import (
    capacity_multiplier,
    density_multiplier,
    redundancy_multiplier,
    cooling_arch_multiplier,
    economizer_base_rate,
    power_dist_multiplier,
    containment_factor,
)


def _sizing_factor(
    subsystem: str,
    cfg: dict,
    inputs: CalculatorInputs,
    derived: dict,
) -> float:
    """Compute the sizing quantity for a subsystem based on its unit type."""
    unit = cfg["unit"]
    if unit == "per_watt":
        return inputs.it_load_kw * 1000  # convert kW → W
    if unit == "per_watt_cooling":
        return derived["cooling_load_kw"] * 1000
    if unit == "per_rack":
        return derived["num_racks"]
    if unit == "per_sqft":
        return derived["white_space_sqft"]
    if unit == "per_sqft_building":
        return derived["total_building_sqft"]
    if unit == "fixed":
        return 1.0
    if unit == "fixed_plus_per_kw":
        return 1.0  # handled specially below
    return inputs.it_load_kw * 1000  # fallback


def compute_subsystem(
    name: str,
    inputs: CalculatorInputs,
    derived: dict,
) -> SubsystemResult | None:
    """Compute the full cost for one subsystem.

    Returns None if the subsystem should be excluded (e.g., building shell
    toggled off, containment set to none, economizer not selected).
    """
    cfg = BASE_COSTS.get(name)
    if cfg is None:
        return None

    # --- Skip logic ---
    if name == "building_shell" and not inputs.include_building_shell:
        return None
    if name == "raised_floor" and not inputs.include_raised_floor:
        return None
    if name == "containment":
        cf = containment_factor(inputs.containment)
        if cf == 0.0:
            return None
    if name == "economizer":
        eco_base = economizer_base_rate(inputs.cooling)
        if eco_base == 0.0:
            return None

    # --- Base rate (may be modified by architecture) ---
    base_rate = cfg["base_rate"]

    # Architecture-specific adjustments
    if name in ("chiller", "crac_crah", "cooling_dist"):
        base_rate *= cooling_arch_multiplier(inputs.cooling, name)
    if name == "economizer":
        base_rate = economizer_base_rate(inputs.cooling)
    if name == "pdu":
        base_rate *= power_dist_multiplier(inputs.power_dist)
    if name == "containment":
        base_rate *= containment_factor(inputs.containment)

    # --- Sizing factor ---
    sizing = _sizing_factor(name, cfg, inputs, derived)

    # Special handling for fixed_plus_per_kw
    if cfg["unit"] == "fixed_plus_per_kw":
        raw_material = base_rate + cfg.get("per_kw_rate", 0) * inputs.it_load_kw
    else:
        raw_material = base_rate * sizing

    # --- Apply multipliers ---
    cap_m = capacity_multiplier(inputs.it_load_kw, name)
    den_m = density_multiplier(inputs.kw_per_rack, name)
    red_m_mat = redundancy_multiplier(inputs.redundancy, name, "material")

    material = raw_material * cap_m * den_m * red_m_mat

    # Installation and engineering
    red_m_inst = redundancy_multiplier(inputs.redundancy, name, "installation")
    red_m_eng = redundancy_multiplier(inputs.redundancy, name, "engineering")

    installation = material * cfg["install_fraction"] * red_m_inst
    engineering = material * cfg["engineering_fraction"] * red_m_eng

    # Location factor
    material *= inputs.location_factor
    installation *= inputs.location_factor
    engineering *= inputs.location_factor

    return SubsystemResult(
        name=name,
        display_name=cfg["display_name"],
        category=cfg["category"],
        material_cost=material,
        installation_cost=installation,
        engineering_cost=engineering,
        unit_type=cfg["unit"],
        sizing_quantity=sizing,
        base_rate=base_rate,
        capacity_mult=cap_m,
        density_mult=den_m,
        redundancy_mult_material=red_m_mat,
    )
