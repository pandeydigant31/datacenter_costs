"""Derived-quantity computations and unit-conversion helpers."""

from __future__ import annotations

import math
from dccc.config import (
    SQFT_PER_RACK,
    BUILDING_SQFT_MULTIPLIER,
    DEFAULT_COOLING_FACTOR,
)


def compute_derived(it_load_kw: float, kw_per_rack: float) -> dict:
    """Compute derived physical quantities from the primary inputs.

    Returns a dict with:
        num_racks          – number of racks (rounded up)
        white_space_sqft   – raised-floor / white-space area
        total_building_sqft– total building footprint (incl. mech rooms, offices)
        cooling_load_kw    – heat that the cooling system must reject
    """
    num_racks = max(1, math.ceil(it_load_kw / kw_per_rack))
    white_space_sqft = num_racks * SQFT_PER_RACK
    total_building_sqft = white_space_sqft * BUILDING_SQFT_MULTIPLIER
    cooling_load_kw = it_load_kw * DEFAULT_COOLING_FACTOR
    return {
        "num_racks": num_racks,
        "white_space_sqft": white_space_sqft,
        "total_building_sqft": total_building_sqft,
        "cooling_load_kw": cooling_load_kw,
    }


def fmt_currency(value: float) -> str:
    """Format a dollar amount with commas and appropriate suffix."""
    if abs(value) >= 1e9:
        return f"${value / 1e9:.2f}B"
    if abs(value) >= 1e6:
        return f"${value / 1e6:.2f}M"
    if abs(value) >= 1e3:
        return f"${value / 1e3:.1f}K"
    return f"${value:,.0f}"
