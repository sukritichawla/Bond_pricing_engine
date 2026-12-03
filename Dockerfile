FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY tests/ ./tests/
COPY data/ ./data/
COPY README.md SUBMISSION.md ./

RUN pytest -q

CMD ["python", "-m", "bond_engine.cli", "--input", "data/sample_bonds.json", "--output", "out/results.json", "--benchmark-runs", "1000"]
