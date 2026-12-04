# SUBMISSION.md

Submission Header: Problem 1 - High-Precision Bond Pricing Engine
Candidate Name: Sukriti Chawla
Institution & Roll Identifier: VIT Chennai | 23BAI1304
GitHub Repository Link: https://github.com/sukritichawla/Bond_pricing_engine
Target Commit Hash: b1eaa8250f33cc29a28c2c6f0d7da612b31e7f77

## 1. Problem Definition
The engine performs deterministic bond valuation across term-sheet and market inputs alongside price elasticity of demand without floating-point precision drift or precomputed lookup tables. It supports ACT/365F and 30/360 day-count conventions, coupon/cash-flow schedules with stub handling, clean price, dirty price, accrued interest, implied yield to maturity (YTM), and demand elasticity.

## 2. Solution Approach with Usecase
A batch workflow takes JSON bond term sheets and demand parameters and produces audited valuations:
1. Pydantic models validate inputs, block float values, and enforce date ordering.
2. Calendar and day-count routines build post-settlement cash flows and year fractions.
3. Pricing calculates dirty price, accrued interest, clean price, implied YTM, and demand elasticity Q(P) = Q0 * (P / P0)^epsilon under a 28-digit Decimal context.
4. Summary metrics print to stdout while full exact and quantized results write to JSON.

Trade-off & Rationale: 28-digit Decimal arithmetic sacrifices raw float speed to eliminate rounding drift and guarantee repeatable financial figures across runs.

## 3. User Interface Design
The CLI (python -m bond_engine.cli) accepts --input, --output, and --benchmark-runs, emitting benchmark and throughput metrics to stdout and full valuation payloads (*_exact strings and quantized outputs) to the target file. Makefile (make run) and Dockerfile provide single-command setup, testing, and execution.

## 4. System Architecture & Technical Approach
Formulation: Cash flows CF_t discounted at yield y over day-count year fractions tau_t yield dirty price P_dirty = sum(CF_t / (1 + y)^tau_t), clean price P_clean = P_dirty - AI, implied YTM via root finding on P_dirty(y) - target = 0, and demand Q(P) = Q0 * (P / P0)^epsilon.
Selection & Fit: Python decimal.Decimal (28-digit precision) and Pydantic schemas suit financial accuracy and strict input contracts; bracketed bisection gives guaranteed convergence on monotonic price-yield curves; stateless functions with decimal.localcontext() fit safe batch execution.

## 5. Invariants, Concurrency & Edge Conditions
Invariants: Float inputs are rejected; maturity_date > issue_date and issue_date <= settlement_date < maturity_date; price strictly decreases as yield rises for positive cash flows (verified via Hypothesis); clean_price = dirty_price - accrued_interest; price_elasticity <= 0; repeated runs are deterministic within the 3-minute execution budget. Stateless alue_bond() and decimal.localcontext() prevent cross-call context mutation.
Edge Cases Tested: Zero-coupon bonds, short stubs, settlement on issue date, invalid/reversed dates, Hypothesis property tests, and UTF-8 BOM JSON inputs.

## 6. Empirical Benchmarks & Performance Metrics
Environment & Baseline: Windows 11, Python 3.12.0, pytest 8.3.3, hypothesis 6.115.3, pydantic 2.9.2; dataset of 4 sample bonds across 500 batch runs (2,000 total valuations).
Results: Primary pass 45.6544 ms; batch latency min 37.4969 ms, p50 43.6273 ms, p95 51.6437 ms, p99 74.3747 ms, max 114.6082 ms, mean 44.8525 ms; throughput 89.18 valuations/sec; test suite 12 passed in 1.83s.

## 7. Trade-Off Analysis & Scalability Limits
Trade-Offs: Exact 28-digit Decimal math and bracketed bisection favor precision and guaranteed convergence over raw float throughput and higher-order root-finding speed.
10x Scale Bottlenecks & Remediation: At 10x bond volume or benchmark iterations, repeated schedule generation and per-cash-flow Decimal operations dominate runtime. Remediate by memoizing immutable cash-flow schedules keyed by term-sheet/settlement parameters and precomputing time/discount factors for repeated yield grids.

## 8. AI Assistance Audit Log
Tools Used: Gemini and PowerShell scripting workflows.
Flawed Output & Fix: PowerShell file writes introduced a UTF-8 BOM (\ufeff), breaking pyproject.toml parsing and json.loads(), while Windows cmd.exe-backed make failed on POSIX PYTHONPATH=src prefixes. Diagnosed by inspecting file encodings and make recipe invocations; fixed by writing BOM-free UTF-8, reading JSON with encoding="utf-8-sig", and removing PYTHONPATH=src prefixes from Makefile recipes.
