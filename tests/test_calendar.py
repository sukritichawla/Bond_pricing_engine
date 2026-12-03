from datetime import date
from decimal import Decimal

import pytest

from bond_engine.calendar import (
    build_future_cash_flows,
    day_count_fraction,
    generate_schedule_dates,
)
from bond_engine.models import (
    BondTermSheet,
    CouponFrequency,
    DayCountConvention,
)


def test_day_count_act_365f_and_30_360():
    d1 = date(2026, 1, 1)
    d2 = date(2026, 7, 1)  # 181 days in non-leap year

    act = day_count_fraction(d1, d2, DayCountConvention.ACT_365F)
    assert act == Decimal("181") / Decimal("365")

    thirty = day_count_fraction(date(2026, 1, 31), date(2026, 3, 31), DayCountConvention.THIRTY_360)
    # 30/360: d1=min(31,30)=30, d2=min(31,30)=30 -> (2*360 + 2*30 + 0)/360? Wait: same year!
    # (2026-2026)*360 + (3-1)*30 + (30-30) = 60 days -> 60/360
    assert thirty == Decimal("60") / Decimal("360")


def test_day_count_rejects_reversed_dates():
    with pytest.raises(ValueError):
        day_count_fraction(date(2026, 5, 10), date(2026, 5, 1), DayCountConvention.ACT_365F)


def test_schedule_filters_past_coupons_and_attaches_principal_at_maturity():
    sheet = BondTermSheet(
        bond_id="TEST-SEMI",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.SEMI_ANNUAL,
        issue_date=date(2024, 1, 1),
        maturity_date=date(2027, 1, 1),
        settlement_date=date(2026, 2, 1),
        redemption_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_365F,
        yield_to_maturity=Decimal("0.07"),
        base_price=Decimal("1000"),
        base_demand=Decimal("1000"),
        price_elasticity=Decimal("-1.0"),
    )
    sched = generate_schedule_dates(sheet.issue_date, sheet.maturity_date, sheet.frequency)
    assert sched[-1] == date(2027, 1, 1)

    flows = build_future_cash_flows(sheet)
    assert all(cf.payment_date > sheet.settlement_date for cf in flows)
    assert flows[-1].payment_date == date(2027, 1, 1)
    assert flows[-1].principal_amount == Decimal("1000")
    assert flows[-1].total_cash_flow == flows[-1].coupon_amount + Decimal("1000")
