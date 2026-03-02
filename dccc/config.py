"""
Single source of truth for the Data Center Capital Cost Calculator.

All coefficients, enums, constants, and dataclass definitions live here.
Nothing is hardcoded in the model logic — change a number here and
the entire calculator updates.

Methodology: Schneider Electric's published approach uses a multiplier-based
model where each subsystem has a base cost rate adjusted by three independent
multipliers for capacity (economies of scale), density (kW/rack effects), and
redundancy. We reverse-engineer reasonable coefficients from industry benchmarks.

Sources:
    - SE Blog 2012: https://blog.se.com/datacenter/architecture/2012/06/28/...
    - SE Blog 2016 (v2.0 update): https://blog.se.com/datacenter/2016/05/04/...
    - Turner & Townsend Data Centre Cost Index 2025
    - Industry consensus: $7-10/W for Tier III, ~$6/W full facility baseline
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class RedundancyLevel(Enum):
    """Data center redundancy architectures."""
    N = "N"              # No redundancy — single path
    N_PLUS_1 = "N+1"    # One spare unit per group (Tier II/III)
    TWO_N = "2N"         # Fully duplicated paths (Tier IV)
    TWO_N_PLUS_1 = "2N+1"  # Duplicated + one spare (premium Tier IV)


class CoolingArchitecture(Enum):
    """Cooling system architecture options."""
    ROOM_CRAC_DX = "room_crac_dx"
    ROOM_CRAH_CW = "room_crah_chilled_water"
    IN_ROW_CW = "in_row_chilled_water"
    INDIRECT_AIR = "indirect_air_economizer"
    CW_ECONOMIZER = "chilled_water_economizer"


class PowerDistribution(Enum):
    """Power distribution topology from UPS to rack."""
    PANELBOARDS = "panelboards"
    BUSWAY = "busway"
    RPP = "rpp"
    RACK_PDU = "rack_pdu"


class ContainmentType(Enum):
    """Airflow containment options."""
    NONE = "none"
    HOT_AISLE = "hot_aisle"
    COLD_AISLE = "cold_aisle"


# ---------------------------------------------------------------------------
# Dataclasses — Inputs, Outputs
# ---------------------------------------------------------------------------

@dataclass
class CalculatorInputs:
    """All user-facing inputs to the cost calculator."""
    it_load_kw: float                  # Total IT power load (kW)
    kw_per_rack: float = 5.0           # Average power density per rack
    redundancy: RedundancyLevel = RedundancyLevel.N_PLUS_1
    cooling: CoolingArchitecture = CoolingArchitecture.ROOM_CRAH_CW
    power_dist: PowerDistribution = PowerDistribution.RPP
    containment: ContainmentType = ContainmentType.HOT_AISLE
    include_building_shell: bool = True
    include_raised_floor: bool = True
    location_factor: float = 1.0       # Regional cost multiplier (0.7=low, 1.3=high)


@dataclass
class SubsystemResult:
    """Cost breakdown for one subsystem."""
    name: str
    display_name: str
    category: str                      # "power", "cooling", "infrastructure"
    material_cost: float
    installation_cost: float
    engineering_cost: float
    unit_type: str                     # What the base rate is denominated in
    sizing_quantity: float             # How many units (kW, racks, sqft) were sized
    base_rate: float                   # The base rate used (before multipliers)
    capacity_mult: float               # Applied capacity multiplier
    density_mult: float                # Applied density multiplier
    redundancy_mult_material: float    # Applied redundancy multiplier (material)

    @property
    def total_cost(self) -> float:
        return self.material_cost + self.installation_cost + self.engineering_cost

    @property
    def cost_per_watt(self) -> float:
        """Cost per watt of IT load — computed from the parent calculator's IT load."""
        # This is set after creation by the calculator, since we need the total IT load
        return 0.0


@dataclass
class CalculatorResult:
    """Complete output from the cost calculator."""
    inputs: CalculatorInputs
    subsystems: List[SubsystemResult]
    derived: Dict[str, float]          # num_racks, white_space_sqft, etc.

    @property
    def total_cost(self) -> float:
        return sum(s.total_cost for s in self.subsystems)

    @property
    def cost_per_watt(self) -> float:
        return self.total_cost / (self.inputs.it_load_kw * 1000) if self.inputs.it_load_kw > 0 else 0.0

    def by_category(self) -> Dict[str, float]:
        """Total cost grouped by category (power, cooling, infrastructure)."""
        cats: Dict[str, float] = {}
        for s in self.subsystems:
            cats[s.category] = cats.get(s.category, 0.0) + s.total_cost
        return cats

    def by_cost_type(self) -> Dict[str, float]:
        """Total cost grouped by type (material, installation, engineering)."""
        return {
            "material": sum(s.material_cost for s in self.subsystems),
            "installation": sum(s.installation_cost for s in self.subsystems),
            "engineering": sum(s.engineering_cost for s in self.subsystems),
        }

    def to_records(self) -> List[Dict]:
        """Flat list of dicts for DataFrame conversion."""
        it_watts = self.inputs.it_load_kw * 1000
        records = []
        for s in self.subsystems:
            records.append({
                "Subsystem": s.display_name,
                "Category": s.category.title(),
                "Material ($)": s.material_cost,
                "Installation ($)": s.installation_cost,
                "Engineering ($)": s.engineering_cost,
                "Total ($)": s.total_cost,
                "$/W": s.total_cost / it_watts if it_watts > 0 else 0,
                "% of Total": 0,  # filled in after
            })
        total = self.total_cost
        for r in records:
            r["% of Total"] = r["Total ($)"] / total * 100 if total > 0 else 0
        return records


# ---------------------------------------------------------------------------
# Physical Constants & Derived Quantity Parameters
# ---------------------------------------------------------------------------

SQFT_PER_RACK = 27.0          # SE standard: 27 sqft of white space per rack
BUILDING_SQFT_MULTIPLIER = 2.5  # Total building ≈ 2.5× white space (mech rooms, offices, corridors)
DEFAULT_COOLING_FACTOR = 0.80  # Cooling load ≈ 80% of IT load (rule of thumb)
REFERENCE_CAPACITY_KW = 1000.0  # Reference capacity where capacity multiplier = 1.0
REFERENCE_DENSITY_KW = 5.0     # Reference density where density multiplier = 1.0


# ---------------------------------------------------------------------------
# Capacity Multiplier Exponents
# ---------------------------------------------------------------------------
# Formula: capacity_mult = (it_load_kw / REFERENCE_CAPACITY_KW) ^ exponent
# Negative exponent → larger facilities cost less per watt (economies of scale)

CAPACITY_EXPONENTS = {
    "ups":               -0.12,
    "generator":         -0.10,
    "switchgear":        -0.08,
    "transfer_switch":   -0.08,
    "pdu":               -0.10,
    "chiller":           -0.15,
    "crac_crah":         -0.10,
    "cooling_dist":      -0.12,
    "containment":       -0.06,
    "economizer":        -0.12,
    "racks":             -0.05,
    "raised_floor":      -0.08,
    "cabling":           -0.06,
    "fire_suppression":  -0.10,
    "security":          -0.02,   # Mostly fixed cost, minimal scaling
    "lighting":          -0.08,
    "building_shell":    -0.15,
    "engineering_design": -0.10,
}


# ---------------------------------------------------------------------------
# Density Multiplier Slopes
# ---------------------------------------------------------------------------
# Formula: density_mult = max(0.5, 1.0 + slope * (kw_per_rack - REFERENCE_DENSITY_KW))
# Positive slope → cost increases with density (e.g., concentrated cooling)
# Negative slope → cost decreases with density (e.g., fewer racks needed)

DENSITY_SLOPES = {
    "ups":               0.00,   # UPS is sized by total kW, not density
    "generator":         0.00,   # Same
    "switchgear":        0.00,   # Same
    "transfer_switch":   0.00,   # Same
    "pdu":               0.02,   # Higher density → heavier per-rack distribution
    "chiller":           0.01,   # Concentrated heat slightly harder to reject
    "crac_crah":         0.03,   # High density drives more expensive cooling units
    "cooling_dist":      0.02,   # More piping per unit area
    "containment":       0.01,   # Tighter containment needed
    "economizer":        0.01,
    "racks":            -0.04,   # Fewer racks at high density
    "raised_floor":     -0.04,   # Less floor area
    "cabling":          -0.03,   # Fewer racks to cable
    "fire_suppression": -0.03,   # Less floor area
    "security":          0.00,   # Fixed cost
    "lighting":         -0.04,   # Less floor area
    "building_shell":   -0.04,   # Smaller footprint
    "engineering_design": 0.00,  # Doesn't depend on density
}


# ---------------------------------------------------------------------------
# Redundancy Multipliers (per subsystem)
# ---------------------------------------------------------------------------
# Key insight: redundancy multiplies material costs nearly linearly for power
# systems (you physically add another UPS), but has NO effect on racks/floor.
# Installation and engineering costs increase less than material costs.
# Format: {subsystem: {level: (material_mult, install_mult, engineering_mult)}}

REDUNDANCY_MULTIPLIERS = {
    # --- Power subsystems: full redundancy impact ---
    "ups": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.20, 1.12, 1.05),
        RedundancyLevel.TWO_N:       (2.00, 1.70, 1.30),
        RedundancyLevel.TWO_N_PLUS_1:(2.20, 1.80, 1.40),
    },
    "generator": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.25, 1.15, 1.05),
        RedundancyLevel.TWO_N:       (2.00, 1.70, 1.30),
        RedundancyLevel.TWO_N_PLUS_1:(2.25, 1.80, 1.40),
    },
    "switchgear": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.10, 1.08, 1.05),
        RedundancyLevel.TWO_N:       (1.80, 1.50, 1.25),
        RedundancyLevel.TWO_N_PLUS_1:(1.90, 1.60, 1.30),
    },
    "transfer_switch": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.10, 1.08, 1.03),
        RedundancyLevel.TWO_N:       (2.00, 1.60, 1.20),
        RedundancyLevel.TWO_N_PLUS_1:(2.10, 1.70, 1.25),
    },
    "pdu": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.10, 1.08, 1.03),
        RedundancyLevel.TWO_N:       (1.80, 1.50, 1.20),
        RedundancyLevel.TWO_N_PLUS_1:(1.90, 1.60, 1.25),
    },
    # --- Cooling subsystems: similar but shared piping reduces 2N impact ---
    "chiller": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.25, 1.15, 1.05),
        RedundancyLevel.TWO_N:       (2.00, 1.65, 1.25),
        RedundancyLevel.TWO_N_PLUS_1:(2.25, 1.75, 1.30),
    },
    "crac_crah": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.15, 1.10, 1.05),
        RedundancyLevel.TWO_N:       (1.80, 1.50, 1.20),
        RedundancyLevel.TWO_N_PLUS_1:(1.95, 1.60, 1.25),
    },
    "cooling_dist": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.10, 1.08, 1.03),
        RedundancyLevel.TWO_N:       (1.50, 1.35, 1.15),
        RedundancyLevel.TWO_N_PLUS_1:(1.60, 1.40, 1.20),
    },
    "containment": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N:       (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N_PLUS_1:(1.00, 1.00, 1.00),
    },
    "economizer": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.15, 1.10, 1.05),
        RedundancyLevel.TWO_N:       (1.80, 1.50, 1.20),
        RedundancyLevel.TWO_N_PLUS_1:(1.90, 1.55, 1.25),
    },
    # --- Infrastructure: minimal to no redundancy impact ---
    "racks": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N:       (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N_PLUS_1:(1.00, 1.00, 1.00),
    },
    "raised_floor": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N:       (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N_PLUS_1:(1.00, 1.00, 1.00),
    },
    "cabling": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.05, 1.03, 1.00),
        RedundancyLevel.TWO_N:       (1.50, 1.30, 1.10),
        RedundancyLevel.TWO_N_PLUS_1:(1.55, 1.35, 1.12),
    },
    "fire_suppression": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N:       (1.10, 1.05, 1.00),
        RedundancyLevel.TWO_N_PLUS_1:(1.10, 1.05, 1.00),
    },
    "security": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N:       (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N_PLUS_1:(1.00, 1.00, 1.00),
    },
    "lighting": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N:       (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N_PLUS_1:(1.00, 1.00, 1.00),
    },
    "building_shell": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.00, 1.00, 1.00),
        RedundancyLevel.TWO_N:       (1.15, 1.10, 1.05),
        RedundancyLevel.TWO_N_PLUS_1:(1.15, 1.10, 1.05),
    },
    "engineering_design": {
        RedundancyLevel.N:           (1.00, 1.00, 1.00),
        RedundancyLevel.N_PLUS_1:    (1.10, 1.00, 1.00),
        RedundancyLevel.TWO_N:       (1.30, 1.00, 1.00),
        RedundancyLevel.TWO_N_PLUS_1:(1.40, 1.00, 1.00),
    },
}


# ---------------------------------------------------------------------------
# Base Cost Coefficients
# ---------------------------------------------------------------------------
# Each subsystem's base cost, denominated in the unit specified by "unit".
#
# Target at reference point (1 MW, 5 kW/rack, N+1, with shell):
#   Total ≈ $8.50/W → $8.5M for 1 MW
#   Power ≈ 42% ($3.57M), Cooling ≈ 18% ($1.53M), Infra ≈ 40% ($3.40M)
#
# These rates are for N redundancy at reference capacity/density.
# Multipliers for N+1 etc. are applied on top.

BASE_COSTS = {
    # === POWER SYSTEM ===
    "ups": {
        "display_name": "UPS System",
        "category": "power",
        "base_rate": 0.80,            # $/W — largest single power cost
        "install_fraction": 0.25,
        "engineering_fraction": 0.08,
        "unit": "per_watt",
    },
    "generator": {
        "display_name": "Generator",
        "category": "power",
        "base_rate": 0.55,            # $/W — diesel gen + fuel tank + exhaust
        "install_fraction": 0.30,     # Heavy installation (pads, fuel, exhaust)
        "engineering_fraction": 0.06,
        "unit": "per_watt",
    },
    "switchgear": {
        "display_name": "Switchgear",
        "category": "power",
        "base_rate": 0.40,            # $/W — MV/LV switchgear, breakers
        "install_fraction": 0.20,
        "engineering_fraction": 0.05,
        "unit": "per_watt",
    },
    "transfer_switch": {
        "display_name": "Transfer Switch",
        "category": "power",
        "base_rate": 0.15,            # $/W — ATS/STS units
        "install_fraction": 0.20,
        "engineering_fraction": 0.04,
        "unit": "per_watt",
    },
    "pdu": {
        "display_name": "Power Distribution",
        "category": "power",
        "base_rate": 0.35,            # $/W — PDUs, panelboards, whips
        "install_fraction": 0.25,
        "engineering_fraction": 0.05,
        "unit": "per_watt",
    },

    # === COOLING SYSTEM ===
    "chiller": {
        "display_name": "Chiller Plant",
        "category": "cooling",
        "base_rate": 0.45,            # $/W of cooling load
        "install_fraction": 0.25,
        "engineering_fraction": 0.06,
        "unit": "per_watt_cooling",
    },
    "crac_crah": {
        "display_name": "CRAC/CRAH Units",
        "category": "cooling",
        "base_rate": 0.30,            # $/W of cooling load
        "install_fraction": 0.20,
        "engineering_fraction": 0.05,
        "unit": "per_watt_cooling",
    },
    "cooling_dist": {
        "display_name": "Cooling Distribution",
        "category": "cooling",
        "base_rate": 0.20,            # $/W of cooling load — piping, pumps
        "install_fraction": 0.35,     # Piping is labor-intensive
        "engineering_fraction": 0.05,
        "unit": "per_watt_cooling",
    },
    "containment": {
        "display_name": "Containment",
        "category": "cooling",
        "base_rate": 0.06,            # $/W — hot/cold aisle panels
        "install_fraction": 0.30,
        "engineering_fraction": 0.03,
        "unit": "per_watt",
    },
    "economizer": {
        "display_name": "Economizer",
        "category": "cooling",
        "base_rate": 0.00,            # Only active when economizer architecture selected
        "install_fraction": 0.25,
        "engineering_fraction": 0.08,
        "unit": "per_watt_cooling",
    },

    # === INFRASTRUCTURE ===
    "racks": {
        "display_name": "Racks & Cabinets",
        "category": "infrastructure",
        "base_rate": 1500.0,          # $/rack — standard 42U server rack
        "install_fraction": 0.15,
        "engineering_fraction": 0.02,
        "unit": "per_rack",
    },
    "raised_floor": {
        "display_name": "Raised Floor",
        "category": "infrastructure",
        "base_rate": 55.0,            # $/sqft of white space
        "install_fraction": 0.40,
        "engineering_fraction": 0.05,
        "unit": "per_sqft",
    },
    "cabling": {
        "display_name": "Structured Cabling",
        "category": "infrastructure",
        "base_rate": 2500.0,          # $/rack — copper + fiber per rack position
        "install_fraction": 0.50,     # Very labor-intensive
        "engineering_fraction": 0.05,
        "unit": "per_rack",
    },
    "fire_suppression": {
        "display_name": "Fire Suppression",
        "category": "infrastructure",
        "base_rate": 18.0,            # $/sqft
        "install_fraction": 0.35,
        "engineering_fraction": 0.05,
        "unit": "per_sqft",
    },
    "security": {
        "display_name": "Security Systems",
        "category": "infrastructure",
        "base_rate": 50_000.0,        # Fixed cost — cameras, access control
        "install_fraction": 0.30,
        "engineering_fraction": 0.10,
        "unit": "fixed",
    },
    "lighting": {
        "display_name": "Lighting",
        "category": "infrastructure",
        "base_rate": 12.0,            # $/sqft
        "install_fraction": 0.30,
        "engineering_fraction": 0.03,
        "unit": "per_sqft",
    },
    "building_shell": {
        "display_name": "Building Shell",
        "category": "infrastructure",
        "base_rate": 150.0,           # $/sqft — core & shell construction
        "install_fraction": 0.0,      # Rate already includes labor
        "engineering_fraction": 0.12,
        "unit": "per_sqft_building",  # Uses total building sqft (2.5× white space)
    },
    "engineering_design": {
        "display_name": "Engineering & Design",
        "category": "infrastructure",
        "base_rate": 100_000.0,       # Fixed base component
        "per_kw_rate": 50.0,          # Plus $/kW scaling component
        "install_fraction": 0.0,
        "engineering_fraction": 0.0,  # This IS the engineering cost
        "unit": "fixed_plus_per_kw",
    },
}


# ---------------------------------------------------------------------------
# Cooling Architecture Adjustments
# ---------------------------------------------------------------------------
# These modify the cooling subsystem costs based on the selected architecture.
# Multiplied onto the respective subsystem's cost BEFORE redundancy.

COOLING_ARCHITECTURE = {
    CoolingArchitecture.ROOM_CRAC_DX: {
        "display_name": "Room DX CRAC (Air Cooled)",
        "chiller_mult": 0.0,         # No central chiller — DX units have compressors
        "crac_crah_mult": 1.30,      # DX units more expensive (integrated compressor)
        "cooling_dist_mult": 0.40,   # Minimal piping (refrigerant only)
        "economizer_base": 0.0,
    },
    CoolingArchitecture.ROOM_CRAH_CW: {
        "display_name": "Room CRAH + Chilled Water",
        "chiller_mult": 1.00,
        "crac_crah_mult": 1.00,
        "cooling_dist_mult": 1.00,
        "economizer_base": 0.0,
    },
    CoolingArchitecture.IN_ROW_CW: {
        "display_name": "In-Row Cooling + Chilled Water",
        "chiller_mult": 1.00,
        "crac_crah_mult": 1.20,      # In-row units cost more per unit
        "cooling_dist_mult": 1.15,   # More piping runs to row level
        "economizer_base": 0.0,
    },
    CoolingArchitecture.INDIRECT_AIR: {
        "display_name": "Indirect Air Economizer + DX Backup",
        "chiller_mult": 0.30,        # Small backup chiller only
        "crac_crah_mult": 0.50,      # Reduced mechanical cooling
        "cooling_dist_mult": 0.60,
        "economizer_base": 0.25,     # $/W_cooling for economizer equipment
    },
    CoolingArchitecture.CW_ECONOMIZER: {
        "display_name": "Chilled Water + Water-Side Economizer",
        "chiller_mult": 1.10,        # Economizer-capable chillers cost more
        "crac_crah_mult": 1.00,
        "cooling_dist_mult": 1.10,   # Extra economizer piping
        "economizer_base": 0.15,
    },
}


# ---------------------------------------------------------------------------
# Power Distribution Adjustments
# ---------------------------------------------------------------------------

POWER_DISTRIBUTION = {
    PowerDistribution.PANELBOARDS: {
        "display_name": "Panelboards",
        "pdu_mult": 0.70,            # Cheapest distribution method
    },
    PowerDistribution.BUSWAY: {
        "display_name": "Overhead Busway",
        "pdu_mult": 1.20,            # Flexible but premium
    },
    PowerDistribution.RPP: {
        "display_name": "Remote Power Panels",
        "pdu_mult": 1.00,            # Baseline
    },
    PowerDistribution.RACK_PDU: {
        "display_name": "Intelligent Rack PDUs",
        "pdu_mult": 1.10,
    },
}


# ---------------------------------------------------------------------------
# Containment Adjustments
# ---------------------------------------------------------------------------

CONTAINMENT = {
    ContainmentType.NONE:       0.00,   # No containment → containment cost = $0
    ContainmentType.HOT_AISLE:  1.00,   # Standard
    ContainmentType.COLD_AISLE: 1.10,   # Slightly more panels needed
}


# ---------------------------------------------------------------------------
# Display & UI Helpers
# ---------------------------------------------------------------------------

CATEGORY_COLORS = {
    "power": "#3b82f6",          # Bright blue (rack LEDs)
    "cooling": "#00d4ff",        # Neon cyan (coolant indicators)
    "infrastructure": "#f59e0b", # Amber (warning lights)
}

COST_TYPE_COLORS = {
    "material": "#10b981",       # Electric green (status OK)
    "installation": "#f97316",   # Orange (active indicator)
    "engineering": "#8b5cf6",    # Violet (control panel)
}

# Dark-theme chart settings (used by all Plotly charts)
CHART_BG = "#0a0e1a"
CHART_GRID_COLOR = "rgba(255, 255, 255, 0.05)"
CHART_TEXT_COLOR = "#94a3b8"

REDUNDANCY_DISPLAY = {
    RedundancyLevel.N:           "N (No Redundancy)",
    RedundancyLevel.N_PLUS_1:    "N+1 (Tier II/III)",
    RedundancyLevel.TWO_N:       "2N (Tier IV)",
    RedundancyLevel.TWO_N_PLUS_1:"2N+1 (Premium Tier IV)",
}
