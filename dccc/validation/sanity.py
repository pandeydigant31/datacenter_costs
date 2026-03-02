"""Sanity checks for calculator output."""

from __future__ import annotations

from dccc.config import CalculatorResult


def check_result(result: CalculatorResult) -> list[str]:
    """Return a list of warning strings if any metric is outside expected bounds."""
    warnings: list[str] = []
    cpw = result.cost_per_watt

    if cpw < 1.0:
        warnings.append(f"$/W ({cpw:.2f}) is unrealistically low — check inputs")
    if cpw > 30.0:
        warnings.append(f"$/W ({cpw:.2f}) is unrealistically high — check inputs")

    total = result.total_cost
    if total <= 0:
        warnings.append("Total cost is zero or negative")
        return warnings

    cats = result.by_category()
    for cat, label, lo, hi in [
        ("power", "Power", 20, 60),
        ("cooling", "Cooling", 5, 35),
        ("infrastructure", "Infrastructure", 15, 60),
    ]:
        pct = cats.get(cat, 0) / total * 100
        if pct < lo or pct > hi:
            warnings.append(
                f"{label} proportion ({pct:.1f}%) outside expected {lo}-{hi}% range"
            )

    return warnings
