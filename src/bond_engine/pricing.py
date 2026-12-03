from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional

from bond_engine.calendar import (
    build_future_cash_flows,
    day_count_fraction,
    generate_schedule_dates,
)
from bond_engine.models import (
    BondTermSheet,
    BondValuationResult,
    CashFlowEvent,
    ElasticityResult,
    PricingContext,
)


def _decimal_pow(base: Decimal, exp: Decimal) -> Decimal:
    """Exact high-precision power helper using Decimal exp/ln."""
    if exp == Decimal("0"):
        return Decimal("1")
    if base <= Decimal("0"):
        raise ValueError("Base must be strictly positive for non-integer Decimal exponentiation.")
    return (exp * base.ln()).exp()


def calculate_accrued_interest(term_sheet: BondTermSheet) -> Decimal:
    """Compute accrued interest from the most recent coupon/issue date up to settlement_date."""
    if term_sheet.coupon_rate == Decimal("0"):
        return Decimal("0")

    schedule_dates = generate_schedule_dates(
        issue_date=term_sheet.issue_date,
        maturity_date=term_sheet.maturity_date,
        frequency=term_sheet.frequency,
    )
    anchors: List[date] = [term_sheet.issue_date] + schedule_dates

    prev_date: date = anchors[0]
    next_date: Optional[date] = None
    for d in anchors:
        if d <= term_sheet.settlement_date:
            prev_date = d
        elif next_date is None:
            next_date = d
            break

    if next_date is None or term_sheet.settlement_date <= prev_date:
        return Decimal("0")

    with PricingContext():
        full_coupon = (
            term_sheet.face_value * term_sheet.coupon_rate / Decimal(int(term_sheet.frequency))
        )
        full_span = day_count_fraction(prev_date, next_date, term_sheet.day_count)
        elapsed_span = day_count_fraction(prev_date, term_sheet.settlement_date, term_sheet.day_count)
        if full_span <= Decimal("0"):
            return Decimal("0")
        return full_coupon * (elapsed_span / full_span)


def price_from_yield(
    term_sheet: BondTermSheet,
    ytm: Decimal,
    cash_flows: Optional[List[CashFlowEvent]] = None,
) -> Decimal:
    """Compute dirty price given a yield-to-maturity (`ytm`) using periodic compounding."""
    if ytm <= Decimal("-1"):
        raise ValueError("Yield must be strictly greater than -1.0 (-100%).")

    flows = cash_flows if cash_flows is not None else build_future_cash_flows(term_sheet)
    freq = Decimal(int(term_sheet.frequency))

    with PricingContext():
        dirty_price = Decimal("0")
        discount_factor_base = Decimal("1") + (ytm / freq)
        if discount_factor_base <= Decimal("0"):
            raise ValueError("Discount base became non-positive; check yield and coupon frequency.")

        for event in flows:
            t_years = day_count_fraction(
                term_sheet.settlement_date,
                event.payment_date,
                term_sheet.day_count,
            )
            periods = t_years * freq
            pv = event.total_cash_flow / _decimal_pow(discount_factor_base, periods)
            dirty_price += pv

        return dirty_price


def solve_implied_ytm(
    term_sheet: BondTermSheet,
    target_dirty_price: Decimal,
    cash_flows: Optional[List[CashFlowEvent]] = None,
    tol: Decimal = Decimal("1e-12"),
    max_iter: int = 100,
) -> Decimal:
    """Solve implied YTM for a target dirty price via bracketed bisection/secant fallback."""
    if target_dirty_price <= Decimal("0"):
        raise ValueError("Target dirty price must be strictly positive.")

    flows = cash_flows if cash_flows is not None else build_future_cash_flows(term_sheet)

    with PricingContext():
        low = Decimal("-0.50")
        high = Decimal("2.00")

        p_low = price_from_yield(term_sheet, low, flows)
        p_high = price_from_yield(term_sheet, high, flows)

        # Expand upper bound if price at high yield is still above target
        expand_steps = 0
        while p_high > target_dirty_price and expand_steps < 25:
            high = high * Decimal("2") + Decimal("0.5")
            p_high = price_from_yield(term_sheet, high, flows)
            expand_steps += 1

        # Expand lower bound if price at low yield is still below target
        low_steps = 0
        while p_low < target_dirty_price and low > Decimal("-0.95") and low_steps < 25:
            low = (low + Decimal("-0.95")) / Decimal("2")
            p_low = price_from_yield(term_sheet, low, flows)
            low_steps += 1

        for _ in range(max_iter):
            mid = (low + high) / Decimal("2")
            p_mid = price_from_yield(term_sheet, mid, flows)
            diff = p_mid - target_dirty_price
            if abs(diff) <= tol or (high - low) <= tol:
                return mid

            # Price decreases as yield increases for positive cash flows
            if p_mid > target_dirty_price:
                low = mid
            else:
                high = mid

        return (low + high) / Decimal("2")


def evaluate_elasticity(term_sheet: BondTermSheet, evaluated_price: Decimal) -> ElasticityResult:
    """Evaluate constant-elasticity demand Q(P) = Q0 * (P / P0)^epsilon at `evaluated_price`."""
    if evaluated_price <= Decimal("0"):
        raise ValueError("Evaluated price must be strictly positive.")

    with PricingContext():
        price_ratio = evaluated_price / term_sheet.base_price
        projected_demand = term_sheet.base_demand * _decimal_pow(
            price_ratio, term_sheet.price_elasticity
        )
        projected_notional = evaluated_price * projected_demand
        demand_change_pct = (
            (projected_demand - term_sheet.base_demand) / term_sheet.base_demand
        ) * Decimal("100")

        return ElasticityResult(
            reference_price=term_sheet.base_price,
            reference_demand=term_sheet.base_demand,
            elasticity=term_sheet.price_elasticity,
            evaluated_price=evaluated_price,
            projected_demand=projected_demand,
            projected_notional_value=projected_notional,
            demand_change_pct=demand_change_pct,
        )


def value_bond(term_sheet: BondTermSheet) -> BondValuationResult:
    """Run complete deterministic valuation for a single bond term sheet."""
    flows = build_future_cash_flows(term_sheet)

    with PricingContext():
        dirty_price = price_from_yield(term_sheet, term_sheet.yield_to_maturity, flows)
        accrued_interest = calculate_accrued_interest(term_sheet)
        clean_price = dirty_price - accrued_interest

        implied_ytm: Optional[Decimal] = None
        if term_sheet.market_price is not None:
            target_dirty = term_sheet.market_price + accrued_interest
            implied_ytm = solve_implied_ytm(term_sheet, target_dirty, flows)

        elasticity_eval_price = (
            term_sheet.market_price if term_sheet.market_price is not None else clean_price
        )
        elasticity_res = evaluate_elasticity(term_sheet, elasticity_eval_price)

        return BondValuationResult(
            bond_id=term_sheet.bond_id,
            settlement_date=term_sheet.settlement_date,
            maturity_date=term_sheet.maturity_date,
            day_count=term_sheet.day_count,
            dirty_price=dirty_price,
            accrued_interest=accrued_interest,
            clean_price=clean_price,
            implied_ytm_from_market=implied_ytm,
            remaining_cash_flows=len(flows),
            elasticity=elasticity_res,
        )


def quantize_money(amount: Decimal, places: str = "0.000001") -> Decimal:
    """Helper for clean reporting serialization without altering internal high-precision math."""
    return amount.quantize(Decimal(places), rounding=ROUND_HALF_UP)
