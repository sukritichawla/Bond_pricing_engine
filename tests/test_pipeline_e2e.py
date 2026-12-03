import json
from pathlib import Path

from bond_engine.pipeline import run_batch_pipeline


def test_end_to_end_sample_dataset(tmp_path: Path):
    out_file = tmp_path / "results.json"
    report = run_batch_pipeline(
        input_path=Path("data/sample_bonds.json"),
        output_path=out_file,
        benchmark_runs=10,
    )
    assert out_file.exists()
    loaded = json.loads(out_file.read_text(encoding="utf-8"))
    assert loaded["summary"]["bonds_processed"] == 4
    assert loaded["summary"]["benchmark_runs"] == 10
    assert len(loaded["valuations"]) == 4
