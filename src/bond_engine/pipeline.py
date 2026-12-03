from __future__ import annotations

import json
import statistics
import time
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List

from bond_engine.models import BondTermSheet, BondValuationResult
from bond_engine.pricing import quantize_money, value_bond


def load_term_sheets(input_path: Path) -> List[BondTermSheet]:
    """Load and strictly validate bond term sheets from a JSON file."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    raw_text = input_path.read_text(encoding="utf-8-sig")
    payload = json.loads(raw_text)
    if not isinstance(payload, list) or len(payload) == 0:
        raise ValueError("Input JSON must be a non-empty list of bond term sheets.")

    return [BondTermSheet.model_validate(item) for item in payload]


def _serialize_valuation(res: BondValuationResult) -> Dict[str, Any]:
    """Serialize a valuation result with both exact string representations and quantized display values."""
    return {
        "bond_id": res.bond_id,
        "settlement_date": res.settlement_date.isoformat(),
        "maturity_date": res.maturity_date.isoformat(),
        "day_count": res.day_count.value,
        "remaining_cash_flows": res.remaining_cash_flows,
        "dirty_price_exact": str(res.dirty_price),
        "dirty_price": str(quantize_money(res.dirty_price)),
        "accrued_interest_exact": str(res.accrued_interest),
        "accrued_interest": str(quantize_money(res.accrued_interest)),
        "clean_price_exact": str(res.clean_price),
        "clean_price": str(quantize_money(res.clean_price)),
        "implied_ytm_from_market": (
            str(quantize_money(res.implied_ytm_from_market, "0.00000001"))
            if res.implied_ytm_from_market is not None
            else None
        ),
        "elasticity": {
            "reference_price": str(quantize_money(res.elasticity.reference_price)),
            "reference_demand": str(quantize_money(res.elasticity.reference_demand, "0.01")),
            "elasticity": str(res.elasticity.elasticity),
            "evaluated_price": str(quantize_money(res.elasticity.evaluated_price)),
            "projected_demand": str(quantize_money(res.elasticity.projected_demand, "0.01")),
            "projected_notional_value": str(
                quantize_money(res.elasticity.projected_notional_value, "0.01")
            ),
            "demand_change_pct": str(quantize_money(res.elasticity.demand_change_pct, "0.0001")),
        },
    }


def _percentile(sorted_values: List[float], pct: float) -> float:
    """Compute linear percentile on a pre-sorted list of floats."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return sorted_values[0]
    k = (len(sorted_values) - 1) * (pct / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_values) - 1)
    if f == c:
        return sorted_values[f]
    return sorted_values[f] + (k - f) * (sorted_values[c] - sorted_values[f])


def run_batch_pipeline(
    input_path: Path,
    output_path: Path,
    benchmark_runs: int = 500,
) -> Dict[str, Any]:
    """Execute deterministic batch valuation and collect latency/throughput metrics."""
    if benchmark_runs < 1:
        raise ValueError("benchmark_runs must be at least 1.")

    sheets = load_term_sheets(input_path)

    # Primary deterministic pass
    t0 = time.perf_counter()
    primary_results = [value_bond(sheet) for sheet in sheets]
    primary_elapsed_s = time.perf_counter() - t0

    # Benchmark iterations across the portfolio
    durations_ms: List[float] = []
    for _ in range(benchmark_runs):
        iter_start = time.perf_counter()
        batch_out = [value_bond(sheet) for sheet in sheets]
        iter_ms = (time.perf_counter() - iter_start) * 1000.0
        durations_ms.append(iter_ms)

        # Verify determinism invariant across repeated runs
        for idx, item in enumerate(batch_out):
            if item.clean_price != primary_results[idx].clean_price:
                raise RuntimeError(f"Non-deterministic pricing detected for {item.bond_id}")

    durations_ms.sort()
    total_bench_s = sum(durations_ms) / 1000.0
    total_bond_valuations = benchmark_runs * len(sheets)
    throughput_bonds_per_sec = (
        total_bond_valuations / total_bench_s if total_bench_s > 0 else 0.0
    )

    report: Dict[str, Any] = {
        "summary": {
            "bonds_processed": len(sheets),
            "benchmark_runs": benchmark_runs,
            "total_bond_valuations": total_bond_valuations,
            "primary_pass_elapsed_ms": round(primary_elapsed_s * 1000.0, 4),
            "batch_latency_ms": {
                "min": round(durations_ms[0], 4),
                "p50": round(_percentile(durations_ms, 50.0), 4),
                "p95": round(_percentile(durations_ms, 95.0), 4),
                "p99": round(_percentile(durations_ms, 99.0), 4),
                "max": round(durations_ms[-1], 4),
                "mean": round(statistics.mean(durations_ms), 4),
            },
            "throughput_bonds_per_sec": round(throughput_bonds_per_sec, 2),
        },
        "valuations": [_serialize_valuation(r) for r in primary_results],
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report