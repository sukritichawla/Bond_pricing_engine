from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from bond_engine.models import BondTermSheet, CouponFrequency, DayCountConvention
from bond_engine.pricing import evaluate_elasticity


def _base_sheet(elasticity: str = "-1.5") -> BondTermSheet:
    return BondTermSheet(
        bond_id="ELAS-TEST",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.07"),
        frequency=CouponFrequency.SEMI_ANNUAL,
        issue_date=date(2025, 1, 1),
        maturity_date=date(2028, 1, 1),
        settlement_date=date(2026, 1, 1),
        redemption_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_365F,
        yield_to_maturity=Decimal("0.07"),
        base_price=Decimal("1000"),
        base_demand=Decimal("10000"),
        price_elasticity=Decimal(elasticity),
    )


def test_negative_elasticity_reduces_demand_when_price_rises():
    sheet = _base_sheet("-1.5")
    higher_price = evaluate_elasticity(sheet, Decimal("1100"))
    lower_price = evaluate_elasticity(sheet, Decimal("900"))

    assert higher_price.projected_demand < sheet.base_demand
    assert lower_price.projected_demand > sheet.base_demand
    assert higher_price.demand_change_pct < Decimal("0")
    assert lower_price.demand_change_pct > Decimal("0")


def test_zero_elasticity_keeps_demand_constant():
    sheet = _base_sheet("0")
    res = evaluate_elasticity(sheet, Decimal("1250"))
    assert res.projected_demand == Decimal("10000")
    assert res.demand_change_pct == Decimal("0")


def test_positive_elasticity_rejected():
    with pytest.raises(ValidationError):
        _base_sheet("0.5")
