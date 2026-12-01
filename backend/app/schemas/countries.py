from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class CountryPaymentMethodOut(BaseModel):
    code: str
    label: str
    label_fr: str | None = None
    label_vi: str | None = None
    instructions: str | None = None


class CountryOut(BaseModel):
    country_code: str
    country_name: str
    flag_code: str
    currency_code: str
    currency_symbol: str
    decimal_places: int
    default_locale: str
    exchange_rate: Decimal
    base_fee_usd: Decimal
    per_kg_fee_usd: Decimal
    customs_rate_pct: Decimal
    estimated_days_min: int
    estimated_days_max: int
    local_hub_name: str
    local_hub_address: str | None = None
    local_support_whatsapp: str | None = None
    payment_methods: list[CountryPaymentMethodOut] | list[dict[str, Any]]
