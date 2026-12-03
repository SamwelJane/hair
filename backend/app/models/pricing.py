import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAtMixin, UpdatedAtMixin, UUIDPrimaryKeyMixin
from app.models.enums import DiscountType

if TYPE_CHECKING:
    from app.models.identity import User


class DiscountCode(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "discount_codes"

    code: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    type: Mapped[DiscountType] = mapped_column(Enum(DiscountType, name="discount_type"), nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    min_order_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    usage_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    times_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Renamed from the old app's `active` at the API/schema layer to
    # `is_enabled`: the raw on/off switch alone doesn't mean "currently
    # usable" (expiry/usage-limit also matter) - see schemas.pricing.DiscountCodeStatus
    # for the computed ACTIVE|EXPIRED|EXHAUSTED|DISABLED status.
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CountryShippingRule(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "country_shipping_rules"

    country_code: Mapped[str] = mapped_column(String(2), unique=True, nullable=False, index=True)
    country_name: Mapped[str] = mapped_column(String, nullable=False)
    flag_code: Mapped[str] = mapped_column(String(2), default="", nullable=False)
    currency_code: Mapped[str] = mapped_column(String(3), default="KES", nullable=False)
    currency_symbol: Mapped[str] = mapped_column(String(12), default="KES", nullable=False)
    decimal_places: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    default_locale: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    base_fee_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    per_kg_fee_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    customs_rate_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0, nullable=False)
    fx_spread_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0, nullable=False)
    estimated_days_min: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_days_max: Mapped[int] = mapped_column(Integer, nullable=False)
    local_hub_name: Mapped[str] = mapped_column(String, default="Nairobi Collection Hub", nullable=False)
    local_hub_address: Mapped[str | None] = mapped_column(String, nullable=True)
    local_support_whatsapp: Mapped[str | None] = mapped_column(String, nullable=True)
    payment_methods: Mapped[list[dict]] = mapped_column(JSONB, default=list, nullable=False)
    is_market_ready: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    market_verification_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    market_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    market_verified_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)


class CountryTariffRule(Base, UUIDPrimaryKeyMixin, UpdatedAtMixin):
    """Broker-verified customs rates for one destination and product HS code."""

    __tablename__ = "country_tariff_rules"
    __table_args__ = (
        UniqueConstraint("country_code", "hs_code", "valid_from", name="uq_country_tariff_effective_date"),
        CheckConstraint("duty_rate_pct BETWEEN 0 AND 100", name="ck_country_tariff_duty_rate"),
        CheckConstraint("import_vat_rate_pct BETWEEN 0 AND 100", name="ck_country_tariff_vat_rate"),
        CheckConstraint("other_levy_rate_pct BETWEEN 0 AND 100", name="ck_country_tariff_other_levy_rate"),
        CheckConstraint("valid_until IS NULL OR valid_until >= valid_from", name="ck_country_tariff_validity"),
    )

    country_code: Mapped[str] = mapped_column(
        String(2), ForeignKey("country_shipping_rules.country_code", ondelete="CASCADE"), nullable=False, index=True
    )
    hs_code: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    duty_rate_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    import_vat_rate_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    other_levy_rate_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0, nullable=False)
    source_reference: Mapped[str] = mapped_column(Text, nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    verified_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)


class PricingSetting(Base, UpdatedAtMixin):
    """Singleton row (id='global'). Admin-configurable checkout math inputs."""

    __tablename__ = "pricing_settings"

    id: Mapped[str] = mapped_column(String, primary_key=True, default="global")
    commission_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=10, nullable=False)
    shipping_per_kg_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=60, nullable=False)
    packaging_fee_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=2, nullable=False)
    kes_adjustment: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=4, nullable=False)


class ExchangeRate(Base, UUIDPrimaryKeyMixin, UpdatedAtMixin):
    """Admin-set manual USD -> KES conversion rate. No live FX API, by design -
    history of who changed it and when is captured via AuditLog."""

    __tablename__ = "exchange_rates"
    __table_args__ = (UniqueConstraint("base_currency", "target_currency"),)

    base_currency: Mapped[str] = mapped_column(String, default="USD", nullable=False)
    target_currency: Mapped[str] = mapped_column(String, default="KES", nullable=False)
    rate: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    updated_by_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    updated_by: Mapped["User"] = relationship("User")
