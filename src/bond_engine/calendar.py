from __future__ import annotations

import calendar as pycal
from datetime import date
from decimal import Decimal
from typing import List

from bond_engine.models import (
    BondTermSheet,
    CashFlowEvent,
    CouponFrequency,
    DayCountConvention,
    PricingContext,
)


def _add_months(d: date, months: int) -> date:
    """Add `months` (positive or negative) to `d`, clamping day to end of target month."""
    year = d.year + (d.month - 1 + months) // 12
    month = (d.month - 1 + months) % 12 + 1
    last_day = pycal.monthrange(year, month)[1]
    day = min(d.day, last_day)
    return date(year, month, day)


def day_count_fraction(start: date, end: date, convention: DayCountConvention) -> Decimal:
    """Compute exact day-count fraction between `start` and `end`."""
    if end < start:
        raise ValueError(f"End date {end} cannot be earlier than start date {start}.")
    if end == start:
        return Decimal("0")

    with PricingContext():
        if convention == DayCountConvention.ACT_365F:
            actual_days = Decimal((end - start).days)
            return actual_days / Decimal("365")

        if convention == DayCountConvention.THIRTY_360:
            # US 30/360 convention
            d1 = min(start.day, 30)
            d2 = min(end.day, 30) if d1 == 30 else end.day
            days_360 = (
                (end.year - start.year) * 360
                + (end.month - start.month) * 30
                + (d2 - d1)
            )
            if days_360 < 0:
                days_360 = 0
            return Decimal(days_360) / Decimal("360")

        raise ValueError(f"Unsupported day-count convention: {convention}")


def generate_schedule_dates(
    issue_date: date,
    maturity_date: date,
    frequency: CouponFrequency,
) -> List[date]:
    """Generate coupon dates stepping backward from maturity_date to after issue_date, plus maturity_date."""
    step_months = 12 // int(frequency)
    dates: List[date] = [maturity_date]
    cursor = maturity_date
    step = 1
    while True:
        candidate = _add_months(maturity_date, -step * step_months)
        if candidate <= issue_date:
            break
        dates.append(candidate)
        step += 1
        if step > 2400:
            raise RuntimeError("Schedule generation exceeded maximum iteration guard.")
    dates.reverse()
    return dates


def build_future_cash_flows(term_sheet: BondTermSheet) -> List[CashFlowEvent]:
    """Build cash-flow events strictly after settlement_date, including stub accrual periods."""
    schedule_dates = generate_schedule_dates(
        issue_date=term_sheet.issue_date,
        maturity_date=term_sheet.maturity_date,
        frequency=term_sheet.frequency,
    )

    # Full anchor boundaries around each scheduled payment date
    anchors: List[date] = [term_sheet.issue_date] + schedule_dates
    events: List[CashFlowEvent] = []

    with PricingContext():
        for idx, pay_date in enumerate(schedule_dates):
            if pay_date <= term_sheet.settlement_date:
                continue

            period_start = anchors[idx]
            accrual_start = max(period_start, term_sheet.settlement_date)
            alpha_full = day_count_fraction(period_start, pay_date, term_sheet.day_count)

            if term_sheet.coupon_rate == Decimal("0"):
                coupon_amt = Decimal("0")
            else:
                # Nominal coupon scaled by period accrual fraction relative to full period
                alpha_accrued = day_count_fraction(accrual_start, pay_date, term_sheet.day_count)
                full_period_coupon = (
                    term_sheet.face_value * term_sheet.coupon_rate / Decimal(int(term_sheet.frequency))
                )
                if alpha_full > Decimal("0"):
                    coupon_amt = full_period_coupon * (alpha_accrued / alpha_full)
                else:
                    coupon_amt = Decimal("0")

            principal_amt = (
                term_sheet.redemption_value if pay_date == term_sheet.maturity_date else Decimal("0")
            )
            events.append(
                CashFlowEvent(
                    payment_date=pay_date,
                    coupon_amount=coupon_amt,
                    principal_amount=principal_amt,
                    total_cash_flow=coupon_amt + principal_amt,
                    accrual_start=accrual_start,
                    accrual_end=pay_date,
                )
            )

    return events
