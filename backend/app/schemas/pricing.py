import uuid
from decimal import Decimal

from pydantic import BaseModel, Field


class CartItemIn(BaseModel):
    product_id: uuid.UUID
    variant_id: uuid.UUID | None = None
    quantity: int = Field(ge=1, le=50)


class CheckoutSummaryRequest(BaseModel):
    items: list[CartItemIn] = Field(min_length=1)
    country_code: str = Field(min_length=2, max_length=2)
    discount_code: str | None = None


class PriceCalculateRequest(BaseModel):
    product_id: uuid.UUID
    variant_id: uuid.UUID | None = None
    quantity: int = Field(ge=1, le=50)
    country_code: str = Field(min_length=2, max_length=2)
    discount_code: str | None = None


class PriceBreakdownOut(BaseModel):
    subtotal_usd: Decimal
    shipping_fee_usd: Decimal
    packaging_fee_usd: Decimal = Decimal(0)
    handling_fee_usd: Decimal
    customs_estimate_usd: Decimal
    customs_duty_estimate_usd: Decimal = Decimal(0)
    import_vat_estimate_usd: Decimal = Decimal(0)
    other_levy_estimate_usd: Decimal = Decimal(0)
    discount_usd: Decimal
    total_amount_usd: Decimal
    total_weight_grams: int
    total_amount_kes: Decimal | None = None
    effective_exchange_rate: Decimal | None = None
    currency_code: str = "KES"
    currency_symbol: str = "KSh"
    decimal_places: int = 0
    total_amount_local: Decimal | None = None
