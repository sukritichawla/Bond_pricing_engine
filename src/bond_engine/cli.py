from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from bond_engine.pipeline import run_batch_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic High-Precision Bond Pricing & Elasticity CLI"
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/sample_bonds.json"),
        help="Path to input bond term sheets JSON file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("out/results.json"),
        help="Path to write valuation and benchmark output JSON.",
    )
    parser.add_argument(
        "--benchmark-runs",
        type=int,
        default=500,
        help="Number of full-batch timing iterations to execute.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        report = run_batch_pipeline(
            input_path=args.input,
            output_path=args.output,
            benchmark_runs=args.benchmark_runs,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(report["summary"], indent=2))
    print(f"Wrote full report to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
