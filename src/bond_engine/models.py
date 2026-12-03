from __future__ import annotations

from datetime import date
from decimal import Decimal, localcontext
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

PRECISION = 28


class PricingContext:
    """Context manager enforcing high-precision Decimal arithmetic."""

    def __init__(self, prec: int = PRECISION) -> None:
        self.prec = prec
        self._ctx = localcontext()

    def __enter__(self):
        ctx = self._ctx.__enter__()
        ctx.prec = self.prec
        return ctx

    def __exit__(self, exc_type, exc_val, exc_tb):
        return self._ctx.__exit__(exc_type, exc_val, exc_tb)


class DayCountConvention(str, Enum):
    ACT_365F = "ACT/365F"
    THIRTY_360 = "30/360"


class CouponFrequency(int, Enum):
    ANNUAL = 1
    SEMI_ANNUAL = 2
    QUARTERLY = 4
    MONTHLY = 12


class BondTermSheet(BaseModel):
    bond_id: str = Field(..., min_length=1)
    face_value: Decimal = Field(..., gt=Decimal("0"))
    coupon_rate: Decimal = Field(..., ge=Decimal("0"))
    frequency: CouponFrequency
    issue_date: date
    maturity_date: date
    settlement_date: date
    redemption_value: Decimal = Field(..., gt=Decimal("0"))
    day_count: DayCountConvention
    yield_to_maturity: Decimal = Field(..., gt=Decimal("-0.99"))
    market_price: Optional[Decimal] = Field(default=None, gt=Decimal("0"))
    base_price: Decimal = Field(..., gt=Decimal("0"))
    base_demand: Decimal = Field(..., gt=Decimal("0"))
    price_elasticity: Decimal = Field(..., le=Decimal("0"))

    @field_validator(
        "face_value",
        "coupon_rate",
        "redemption_value",
        "yield_to_maturity",
        "market_price",
        "base_price",
        "base_demand",
        "price_elasticity",
        mode="before",
    )
    @classmethod
    def _reject_float_and_parse_decimal(cls, value):
        if value is None:
            return None
        if isinstance(value, float):
            raise ValueError("Float inputs are disallowed for financial precision; pass str or Decimal.")
        if isinstance(value, bool):
            raise ValueError("Boolean is not valid for numeric financial field.")
        return Decimal(str(value))

    @model_validator(mode="after")
    def _validate_dates(self) -> "BondTermSheet":
        if self.maturity_date <= self.issue_date:
            raise ValueError("maturity_date must be strictly after issue_date.")
        if self.settlement_date < self.issue_date:
            raise ValueError("settlement_date cannot be before issue_date.")
        if self.settlement_date >= self.maturity_date:
            raise ValueError("settlement_date must be strictly before maturity_date.")
        return self


class CashFlowEvent(BaseModel):
    payment_date: date
    coupon_amount: Decimal
    principal_amount: Decimal
    total_cash_flow: Decimal
    accrual_start: date
    accrual_end: date


class ElasticityResult(BaseModel):
    reference_price: Decimal
    reference_demand: Decimal
    elasticity: Decimal
    evaluated_price: Decimal
    projected_demand: Decimal
    projected_notional_value: Decimal
    demand_change_pct: Decimal


class BondValuationResult(BaseModel):
    bond_id: str
    settlement_date: date
    maturity_date: date
    day_count: DayCountConvention
    dirty_price: Decimal
    accrued_interest: Decimal
    clean_price: Decimal
    implied_ytm_from_market: Optional[Decimal]
    remaining_cash_flows: int
    elasticity: ElasticityResult
