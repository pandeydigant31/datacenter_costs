# Data Center Capital Cost Calculator

An open, educational replica of the [Schneider Electric Data Center Capital Cost Calculator](https://www.se.com/ww/en/work/solutions/system/s1/data-center-and-network-systems/trade-off-tools/data-center-capital-cost-calculator/).

Estimates data center capital expenditure based on IT load, power density, redundancy level, and architecture choices. Every formula and coefficient is transparent and documented.

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

## How It Works

The calculator uses a **multiplier-based cost model** across 18 infrastructure subsystems (UPS, generators, chillers, racks, etc.). Each subsystem cost is:

```
Cost = BaseRate x SizingFactor x CapacityMult x DensityMult x RedundancyMult
```

Three independent multipliers capture economies of scale, rack density effects, and redundancy costs. All coefficients are reverse-engineered from industry benchmarks to produce results within +/- 20% of published data center cost ranges.

## Accuracy

Validated against 7 benchmark scenarios:

| Scenario | Expected $/W | Model Output |
|----------|-------------|-------------|
| Small (100 kW, N) | $10-18/W | ~$17/W |
| Standard (1 MW, N+1) | $7-11/W | ~$9/W |
| Large (5 MW, N+1) | $5-9/W | ~$6/W |
| Tier IV (1 MW, 2N+1) | $11-20/W | ~$15/W |

## Tests

```bash
pip install pytest
python -m pytest tests/ -v
```
