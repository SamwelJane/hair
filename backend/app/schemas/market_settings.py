from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator


class MarketReadinessUpdate(BaseModel):
    ready: bool
    verification_reference: str | None = Field(default=None, min_length=6, max_length=500)


class CountryTariffUpsert(BaseModel):
    country_code: str = Field(min_length=2, max_length=2)
    hs_code: str = Field(min_length=4, max_length=24)
    duty_rate_pct: Decimal = Field(ge=0, le=100)
    import_vat_rate_pct: Decimal = Field(ge=0, le=100)
    other_levy_rate_pct: Decimal = Field(default=Decimal(0), ge=0, le=100)
    source_reference: str = Field(min_length=6, max_length=2000)
    valid_from: date
    valid_until: date | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "CountryTariffUpsert":
        if self.valid_until is not None and self.valid_until < self.valid_from:
            raise ValueError("valid_until cannot be earlier than valid_from")
        return self


class CountryTariffOut(BaseModel):
    id: str
    country_code: str
    hs_code: str
    duty_rate_pct: Decimal
    import_vat_rate_pct: Decimal
    other_levy_rate_pct: Decimal
    source_reference: str
    valid_from: date
    valid_until: date | None
    verified_by_id: str
    updated_at: datetime
