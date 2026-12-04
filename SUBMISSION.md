# SUBMISSION.md

Submission Header: Problem 1 - High-Precision Bond Pricing Engine
Candidate Name: Sukriti Chawla
Institution & Roll Identifier: VIT Chennai | B.Tech AI & ML / Data Science (2027)
GitHub Repository Link: https://github.com/sukritichawla/Bond_pricing_engine
Target Commit Hash: c12b2be32ed689daee4befd1b8d518e85e418f33

## 1. Problem Definition
Deterministic bond valuation across term-sheet and market data plus price elasticity of demand without floating-point precision loss or lookup tables. Supports ACT/365F and 30/360 day counts, schedules with stub handling, clean/dirty price, accrued interest, implied YTM, and demand elasticity.

## 2. Solution Approach with Usecase
A batch workflow supplies JSON bond term sheets and demand parameters.
1. Pydantic validates fields, rejects float values, and checks date ordering.
2. Calendar and day-count routines generate post-settlement cash flows.
3. Pricing computes dirty price, accrued interest, clean price, implied YTM, and elasticity Q(P) = Q0 * (P / P0)^epsilon in 28-digit Decimal context.
4. JSON outputs and latency metrics are written to disk.
Trade-off: Decimal arithmetic avoids float drift at the cost of higher per-cash-flow compute than raw floats.

## 3. User Interface Design
CLI entrypoint (`python -m bond_engine.cli`) with `--input`, `--output`, and `--benchmark-runs`, printing summary metrics to stdout and full exact/quantized valuations to JSON.

## 4. System Architecture & Technical Approach
Layered modules: `models.py` (Decimal context and schemas), `calendar.py` (day count and schedules), `pricing.py` (valuation, bracketed bisection YTM solver, and elasticity), `pipeline.py` (batch runner, determinism check, and benchmarks), and `cli.py`.

## 5. Invariants, Concurrency & Edge Conditions
Enforced invariants: float inputs rejected; `maturity_date > issue_date` and `issue_date <= settlement_date < maturity_date`; price strictly decreases with yield for positive cash flows (verified via Hypothesis); `clean_price = dirty_price - accrued_interest`; deterministic repeated runs; `price_elasticity <= 0`. Stateless `value_bond()` with `decimal.localcontext()` avoids global state mutation. Tested edge cases include zero-coupon bonds, short stubs, settlement on issue date, reversed dates, and UTF-8 BOM JSON.

## 6. Empirical Benchmarks & Performance Metrics
Windows 11, Python 3.12.0, pytest 8.3.3, hypothesis 6.115.3, pydantic 2.9.2, 4 sample bonds, 500 batch runs (2,000 valuations): primary pass 45.6544 ms; batch latency min 37.4969 ms, p50 43.6273 ms, p95 51.6437 ms, p99 74.3747 ms, max 114.6082 ms, mean 44.8525 ms; throughput 89.18 valuations/sec; tests 12 passed in 1.83s.

## 7. Trade-Off Analysis & Scalability Limits
Exact 28-digit Decimal math and bracketed bisection trade speed for precision and guaranteed convergence. At 10x scale, repeated schedule construction and per-cash-flow Decimal transcendental calls become bottlenecks; memoizing schedules and precomputing discount factors remediates this.

## 8. AI Assistance Audit Log
Used Gemini chat and PowerShell workflows. Caught and fixed a UTF-8 BOM (`\ufeff`) issue from PowerShell file writes that caused `pyproject.toml` and `json.loads()` failures by switching output writes to BOM-free UTF-8 and reading JSON with `encoding="utf-8-sig"`.
