import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class CreateDiscountCodeRequest(BaseModel):
    code: str = Field(min_length=1)
    type: Literal["percent", "fixed"]
    value: Decimal
    min_order_usd: Decimal | None = None
    usage_limit: int | None = None
    expires_at: date | None = None


class DiscountCodeOut(BaseModel):
    id: uuid.UUID
    code: str
    type: str
    value: Decimal
    min_order_usd: Decimal | None
    usage_limit: int | None
    times_used: int
    expires_at: datetime | None
    is_enabled: bool
    status: Literal["ACTIVE", "EXPIRED", "EXHAUSTED", "DISABLED"]


class UpdateExchangeRateRequest(BaseModel):
    rate: Decimal = Field(gt=0)
    target_currency: str = Field(default="KES", min_length=3, max_length=3)


class ExchangeRateOut(BaseModel):
    target_currency: str = "KES"
    rate: Decimal
    updated_by_name: str
    updated_at: datetime


class UpdatePricingSettingsRequest(BaseModel):
    commission_pct: Decimal = Field(ge=0)
    shipping_per_kg_usd: Decimal = Field(ge=0)
    packaging_fee_usd: Decimal = Field(ge=0)
    kes_adjustment: Decimal


class PricingSettingsOut(BaseModel):
    commission_pct: Decimal
    shipping_per_kg_usd: Decimal
    packaging_fee_usd: Decimal
    kes_adjustment: Decimal


class UpsertShippingRuleRequest(BaseModel):
    country_code: str = Field(min_length=2, max_length=2)
    country_name: str = Field(min_length=1)
    base_fee_usd: Decimal
    per_kg_fee_usd: Decimal
    customs_rate_pct: Decimal = Decimal(0)
    estimated_days_min: int
    estimated_days_max: int
    currency_code: str = Field(default="KES", min_length=3, max_length=3)
    currency_symbol: str = Field(default="KSh", min_length=1, max_length=12)
    decimal_places: int = Field(default=0, ge=0, le=2)
    default_locale: Literal["en", "fr", "vi"] = "en"
    fx_spread_pct: Decimal = Field(default=Decimal(0), ge=0, le=50)
    is_active: bool = True
    local_hub_name: str | None = None
    local_hub_address: str | None = None
    local_support_whatsapp: str | None = None
    payment_methods: list[dict] | None = None


class ShippingRuleOut(BaseModel):
    country_code: str
    country_name: str
    base_fee_usd: Decimal
    per_kg_fee_usd: Decimal
    customs_rate_pct: Decimal
    estimated_days_min: int
    estimated_days_max: int
    currency_code: str = "KES"
    currency_symbol: str = "KSh"
    decimal_places: int = 0
    default_locale: str = "en"
    fx_spread_pct: Decimal = Decimal(0)
    is_active: bool = True
    local_hub_name: str | None = None
    local_hub_address: str | None = None
    local_support_whatsapp: str | None = None
    payment_methods: list[dict] = Field(default_factory=list)
    is_market_ready: bool = False
    market_verification_reference: str | None = None
    market_verified_at: datetime | None = None
    market_verified_by_id: uuid.UUID | None = None
