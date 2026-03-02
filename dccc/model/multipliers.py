"""
Multiplier functions that adjust base subsystem costs.

The SE calculator uses three independent, multiplicative adjustments:

1. **Capacity multiplier** – economies of scale (power law)
2. **Density multiplier**  – kW-per-rack impact (linear)
3. **Redundancy multiplier** – per subsystem × cost type (lookup table)

Plus architecture-specific adjustments for cooling and power distribution.
"""

from __future__ import annotations

from dccc.config import (
    CAPACITY_EXPONENTS,
    DENSITY_SLOPES,
    REDUNDANCY_MULTIPLIERS,
    COOLING_ARCHITECTURE,
    POWER_DISTRIBUTION,
    CONTAINMENT,
    REFERENCE_CAPACITY_KW,
    REFERENCE_DENSITY_KW,
    RedundancyLevel,
    CoolingArchitecture,
    PowerDistribution,
    ContainmentType,
)


# ---------------------------------------------------------------------------
# Capacity multiplier
# ---------------------------------------------------------------------------

def capacity_multiplier(it_load_kw: float, subsystem: str) -> float:
    """Economy-of-scale multiplier.

    Formula
    -------
        mult = (it_load_kw / 1000) ** exponent

    The exponent is negative, so larger facilities get a multiplier < 1
    (cheaper per watt) and smaller facilities get > 1 (more expensive).

    At the reference point (1000 kW = 1 MW), the multiplier is exactly 1.0.
    """
    exp = CAPACITY_EXPONENTS.get(subsystem, -0.10)
    if it_load_kw <= 0:
        return 1.0
    ratio = it_load_kw / REFERENCE_CAPACITY_KW
    return ratio ** exp


# ---------------------------------------------------------------------------
# Density multiplier
# ---------------------------------------------------------------------------

def density_multiplier(kw_per_rack: float, subsystem: str) -> float:
    """Rack-density adjustment multiplier.

    Formula
    -------
        mult = clamp(1.0 + slope × (kw_per_rack − 5.0),  min=0.5)

    Positive slope → subsystem costs MORE at higher density
        (e.g., cooling equipment for concentrated heat loads)
    Negative slope → subsystem costs LESS at higher density
        (e.g., fewer racks means less raised floor)
    Zero slope → subsystem is density-independent
        (e.g., UPS is sized by total kW, not rack count)

    The multiplier is normalized to 1.0 at 5 kW/rack (reference density).
    """
    slope = DENSITY_SLOPES.get(subsystem, 0.0)
    mult = 1.0 + slope * (kw_per_rack - REFERENCE_DENSITY_KW)
    return max(0.5, mult)  # Floor at 0.5 to prevent unrealistic negatives


# ---------------------------------------------------------------------------
# Redundancy multiplier
# ---------------------------------------------------------------------------

def redundancy_multiplier(
    level: RedundancyLevel,
    subsystem: str,
    cost_type: str = "material",
) -> float:
    """Redundancy adjustment, different per subsystem and cost type.

    Parameters
    ----------
    level : RedundancyLevel
        N, N+1, 2N, or 2N+1.
    subsystem : str
        Subsystem key (e.g., "ups", "chiller", "racks").
    cost_type : str
        One of "material", "installation", "engineering".

    Returns
    -------
    float
        Multiplier >= 1.0.  For infrastructure items like racks,
        this is 1.0 regardless of redundancy level.
    """
    idx = {"material": 0, "installation": 1, "engineering": 2}.get(cost_type, 0)
    sub_table = REDUNDANCY_MULTIPLIERS.get(subsystem, {})
    if not sub_table:
        return 1.0
    tup = sub_table.get(level, (1.0, 1.0, 1.0))
    return tup[idx]


# ---------------------------------------------------------------------------
# Architecture adjustments
# ---------------------------------------------------------------------------

def cooling_arch_multiplier(
    arch: CoolingArchitecture,
    subsystem: str,
) -> float:
    """Cooling architecture modifier for a cooling subsystem.

    Returns the multiplier to apply to the subsystem's base cost.
    For non-cooling subsystems, always returns 1.0.
    """
    cfg = COOLING_ARCHITECTURE.get(arch, {})
    mapping = {
        "chiller":      "chiller_mult",
        "crac_crah":    "crac_crah_mult",
        "cooling_dist": "cooling_dist_mult",
    }
    key = mapping.get(subsystem)
    if key is None:
        return 1.0
    return cfg.get(key, 1.0)


def economizer_base_rate(arch: CoolingArchitecture) -> float:
    """Additional $/W_cooling for economizer equipment, if any."""
    cfg = COOLING_ARCHITECTURE.get(arch, {})
    return cfg.get("economizer_base", 0.0)


def power_dist_multiplier(dist: PowerDistribution) -> float:
    """PDU cost multiplier based on distribution topology."""
    cfg = POWER_DISTRIBUTION.get(dist, {})
    return cfg.get("pdu_mult", 1.0)


def containment_factor(ct: ContainmentType) -> float:
    """Returns 0.0 (no containment) or 1.0/1.1 (hot/cold aisle)."""
    return CONTAINMENT.get(ct, 0.0)
