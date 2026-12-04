.PHONY: setup test run bench docker-run

setup:
	python -m pip install --no-cache-dir -r requirements.txt
	python -m pip install --no-deps -e .

test:
	pytest -v

run: setup test
	python -m bond_engine.cli --input data/sample_bonds.json --output out/results.json --benchmark-runs 500

bench: setup
	python -m bond_engine.cli --input data/sample_bonds.json --output out/bench_results.json --benchmark-runs 5000

docker-run:
	docker build -t bond-pricing-engine .
	docker run --rm bond-pricing-engine
