from datetime import date, timedelta
from decimal import Decimal

from hypothesis import given, settings
from hypothesis import strategies as st

from bond_engine.models import BondTermSheet, CouponFrequency, DayCountConvention
from bond_engine.pricing import price_from_yield, value_bond


@given(
    y1=st.decimals(min_value=Decimal("-0.20"), max_value=Decimal("0.10"), allow_nan=False, allow_infinity=False),
    delta=st.decimals(min_value=Decimal("0.005"), max_value=Decimal("0.20"), allow_nan=False, allow_infinity=False),
)
@settings(max_examples=35)
def test_price_strictly_decreases_with_yield_for_positive_cash_flows(y1: Decimal, delta: Decimal):
    y2 = y1 + delta
    sheet = BondTermSheet(
        bond_id="MONO-TEST",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.06"),
        frequency=CouponFrequency.SEMI_ANNUAL,
        issue_date=date(2024, 1, 1),
        maturity_date=date(2029, 1, 1),
        settlement_date=date(2026, 6, 1),
        redemption_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_365F,
        yield_to_maturity=y1,
        base_price=Decimal("1000"),
        base_demand=Decimal("1000"),
        price_elasticity=Decimal("-1.0"),
    )
    p1 = price_from_yield(sheet, y1)
    p2 = price_from_yield(sheet, y2)
    assert p1 > p2


def test_determinism_across_repeated_valuations():
    sheet = BondTermSheet(
        bond_id="DET-TEST",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.075"),
        frequency=CouponFrequency.QUARTERLY,
        issue_date=date(2024, 3, 15),
        maturity_date=date(2028, 3, 15) + timedelta(days=0),
        settlement_date=date(2026, 12, 3),
        redemption_value=Decimal("1000"),
        day_count=DayCountConvention.THIRTY_360,
        yield_to_maturity=Decimal("0.071"),
        base_price=Decimal("1000"),
        base_demand=Decimal("2000"),
        price_elasticity=Decimal("-1.4"),
    )
    r1 = value_bond(sheet)
    r2 = value_bond(sheet)
    assert r1.dirty_price == r2.dirty_price
    assert r1.clean_price == r2.clean_price
    assert r1.accrued_interest == r2.accrued_interest
