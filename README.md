# Bond Pricing & Elasticity Engine

Deterministic bond valuation and demand-elasticity engine using 28-digit Decimal and Pydantic.

## Run

`pytest -v`

`python -m bond_engine.cli --input data/sample_bonds.json --output out/results.json --benchmark-runs 500`
