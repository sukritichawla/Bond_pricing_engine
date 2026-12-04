# Bond Pricing & Elasticity Engine

Deterministic bond valuation and demand-elasticity engine using 28-digit Decimal and Pydantic.

## One-Command Execution

Run **any one** of the options below (not all) to perform setup, run tests, and execute the sample valuation end-to-end in a few seconds (well within the 3-minute limit):

### Option 1: Make
~~~bash
make run
~~~

### Option 2: Docker
~~~bash
docker build -t bond-pricing-engine . && docker run --rm bond-pricing-engine
~~~

### Option 3: Direct Python (If Neither make Nor Docker Is Used)
~~~bash
python -m pip install -r requirements.txt && python -m pip install --no-deps -e . && pytest -v && python -m bond_engine.cli --input data/sample_bonds.json --output out/results.json --benchmark-runs 500
~~~

## Expected Output
- All pytest unit, property-based, and invariant tests pass (12 passed).
- Summary benchmark metrics print to stdout.
- Full precision (Decimal) and rounded bond valuations write to out/results.json.
