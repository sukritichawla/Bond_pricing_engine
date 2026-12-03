from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from bond_engine.models import BondTermSheet, CouponFrequency, DayCountConvention
from bond_engine.pricing import price_from_yield, solve_implied_ytm, value_bond


def _sample_sheet(ytm: str = "0.06", coupon: str = "0.06", market_price: str | None = None) -> BondTermSheet:
    return BondTermSheet(
        bond_id="PAR-TEST",
        face_value=Decimal("1000"),
        coupon_rate=Decimal(coupon),
        frequency=CouponFrequency.SEMI_ANNUAL,
        issue_date=date(2025, 1, 1),
        maturity_date=date(2027, 1, 1),
        settlement_date=date(2025, 1, 1),
        redemption_value=Decimal("1000"),
        day_count=DayCountConvention.THIRTY_360,
        yield_to_maturity=Decimal(ytm),
        market_price=Decimal(market_price) if market_price is not None else None,
        base_price=Decimal("1000"),
        base_demand=Decimal("10000"),
        price_elasticity=Decimal("-1.2"),
    )


def test_rejects_float_inputs():
    with pytest.raises(ValidationError):
        BondTermSheet(
            bond_id="FLOAT-BAD",
            face_value=1000.0,  # type: ignore[arg-type]
            coupon_rate="0.05",
            frequency=2,
            issue_date="2025-01-01",
            maturity_date="2027-01-01",
            settlement_date="2026-01-01",
            redemption_value="1000",
            day_count="ACT/365F",
            yield_to_maturity="0.05",
            base_price="1000",
            base_demand="100",
            price_elasticity="-1.0",
        )


def test_implied_ytm_round_trip():
    sheet = _sample_sheet(ytm="0.0725", coupon="0.0800")
    dirty = price_from_yield(sheet, sheet.yield_to_maturity)
    solved_ytm = solve_implied_ytm(sheet, dirty)
    assert abs(solved_ytm - sheet.yield_to_maturity) < Decimal("1e-9")


def test_clean_dirty_accrued_identity():
    sheet = BondTermSheet(
        bond_id="ACCRUED-CHK",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.SEMI_ANNUAL,
        issue_date=date(2025, 1, 1),
        maturity_date=date(2027, 1, 1),
        settlement_date=date(2025, 4, 1),
        redemption_value=Decimal("1000"),
        day_count=DayCountConvention.THIRTY_360,
        yield_to_maturity=Decimal("0.08"),
        base_price=Decimal("1000"),
        base_demand=Decimal("5000"),
        price_elasticity=Decimal("-1.0"),
    )
    res = value_bond(sheet)
    assert res.accrued_interest > Decimal("0")
    assert res.clean_price == res.dirty_price - res.accrued_interest
