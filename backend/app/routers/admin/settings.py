import uuid
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_db, require_admin, require_strict_admin
from app.models.identity import User
from app.models.pricing import CountryShippingRule, CountryTariffRule, DiscountCode, ExchangeRate
from app.schemas.admin_settings import (
    CreateDiscountCodeRequest,
    DiscountCodeOut,
    ExchangeRateOut,
    PricingSettingsOut,
    ShippingRuleOut,
    UpdateExchangeRateRequest,
    UpdatePricingSettingsRequest,
    UpsertShippingRuleRequest,
)
from app.schemas.market_settings import CountryTariffOut, CountryTariffUpsert, MarketReadinessUpdate
from app.services import market_settings as market_settings_service
from app.services import settings as settings_service
from app.services.pricing_settings import get_pricing_settings

router = APIRouter(prefix="/admin/settings", tags=["admin-settings"], dependencies=[Depends(require_admin)])


def _discount_status(discount: DiscountCode) -> Literal["ACTIVE", "EXPIRED", "EXHAUSTED", "DISABLED"]:
    if not discount.active:
        return "DISABLED"
    if discount.expires_at is not None and discount.expires_at < datetime.now(UTC):
        return "EXPIRED"
    if discount.usage_limit is not None and discount.times_used >= discount.usage_limit:
        return "EXHAUSTED"
    return "ACTIVE"


def _discount_to_out(discount: DiscountCode) -> DiscountCodeOut:
    return DiscountCodeOut(
        id=discount.id, code=discount.code, type=discount.type, value=discount.value,
        min_order_usd=discount.min_order_usd, usage_limit=discount.usage_limit, times_used=discount.times_used,
        expires_at=discount.expires_at, is_enabled=discount.active, status=_discount_status(discount),
    )


# ---------- Discount codes (STRICT admin) ----------


@router.get("/discount-codes", response_model=list[DiscountCodeOut])
async def list_discount_codes(db: AsyncSession = Depends(get_db)) -> list[DiscountCodeOut]:
    codes = (await db.execute(select(DiscountCode).order_by(DiscountCode.created_at.desc()))).scalars().all()
    return [_discount_to_out(c) for c in codes]


@router.post("/discount-codes", response_model=DiscountCodeOut, status_code=201)
async def create_discount_code(
    payload: CreateDiscountCodeRequest, db: AsyncSession = Depends(get_db), admin: User = Depends(require_strict_admin)
) -> DiscountCodeOut:
    discount = await settings_service.create_discount_code(
        db, code=payload.code, discount_type=payload.type, value=payload.value, min_order_usd=payload.min_order_usd,
        usage_limit=payload.usage_limit, expires_at=payload.expires_at, actor_user_id=admin.id,
    )
    return _discount_to_out(discount)


@router.post("/discount-codes/{discount_id}/toggle-active", response_model=DiscountCodeOut)
async def toggle_discount_code(
    discount_id: uuid.UUID, db: AsyncSession = Depends(get_db), admin: User = Depends(require_strict_admin)
) -> DiscountCodeOut:
    try:
        discount = await settings_service.toggle_discount_code_active(db, discount_id, actor_user_id=admin.id)
    except settings_service.DiscountCodeNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _discount_to_out(discount)


# ---------- Exchange rate (STRICT admin) ----------


@router.get("/exchange-rate", response_model=ExchangeRateOut | None)
async def get_exchange_rate(
    target_currency: str = "KES", db: AsyncSession = Depends(get_db)
) -> ExchangeRateOut | None:
    normalized = target_currency.strip().upper()
    rate = await db.scalar(
        select(ExchangeRate)
        .where(ExchangeRate.base_currency == "USD", ExchangeRate.target_currency == normalized)
        .options(selectinload(ExchangeRate.updated_by))
    )
    if rate is None:
        return None
    return ExchangeRateOut(
        target_currency=rate.target_currency,
        rate=rate.rate,
        updated_by_name=rate.updated_by.name,
        updated_at=rate.updated_at,
    )


@router.get("/exchange-rates", response_model=list[ExchangeRateOut])
async def list_exchange_rates(db: AsyncSession = Depends(get_db)) -> list[ExchangeRateOut]:
    rates = (
        (
            await db.execute(
                select(ExchangeRate)
                .where(ExchangeRate.base_currency == "USD")
                .options(selectinload(ExchangeRate.updated_by))
                .order_by(ExchangeRate.target_currency)
            )
        )
        .scalars()
        .all()
    )
    return [
        ExchangeRateOut(
            target_currency=r.target_currency,
            rate=r.rate,
            updated_by_name=r.updated_by.name,
            updated_at=r.updated_at,
        )
        for r in rates
    ]


@router.put("/exchange-rate", response_model=ExchangeRateOut)
async def update_exchange_rate(
    payload: UpdateExchangeRateRequest, db: AsyncSession = Depends(get_db), admin: User = Depends(require_strict_admin)
) -> ExchangeRateOut:
    rate = await settings_service.update_exchange_rate(
        db, rate=payload.rate, target_currency=payload.target_currency, actor_user_id=admin.id
    )
    await db.refresh(rate, attribute_names=["updated_by"])
    return ExchangeRateOut(
        target_currency=rate.target_currency,
        rate=rate.rate,
        updated_by_name=rate.updated_by.name,
        updated_at=rate.updated_at,
    )


# ---------- Pricing settings (STRICT admin) ----------


@router.get("/pricing", response_model=PricingSettingsOut)
async def get_pricing(db: AsyncSession = Depends(get_db)) -> PricingSettingsOut:
    settings = await get_pricing_settings(db)
    return PricingSettingsOut(
        commission_pct=settings.commission_pct, shipping_per_kg_usd=settings.shipping_per_kg_usd,
        packaging_fee_usd=settings.packaging_fee_usd, kes_adjustment=settings.kes_adjustment,
    )


@router.put("/pricing", response_model=PricingSettingsOut)
async def update_pricing(
    payload: UpdatePricingSettingsRequest, db: AsyncSession = Depends(get_db), admin: User = Depends(require_strict_admin)
) -> PricingSettingsOut:
    settings = await settings_service.update_pricing_settings(
        db, commission_pct=payload.commission_pct, shipping_per_kg_usd=payload.shipping_per_kg_usd,
        packaging_fee_usd=payload.packaging_fee_usd, kes_adjustment=payload.kes_adjustment, actor_user_id=admin.id,
    )
    return PricingSettingsOut(
        commission_pct=settings.commission_pct, shipping_per_kg_usd=settings.shipping_per_kg_usd,
        packaging_fee_usd=settings.packaging_fee_usd, kes_adjustment=settings.kes_adjustment,
    )


# ---------- Shipping rules (regular admin, NOT strict - matches the old app) ----------


def _shipping_rule_to_out(r: CountryShippingRule) -> ShippingRuleOut:
    return ShippingRuleOut(
        country_code=r.country_code,
        country_name=r.country_name,
        base_fee_usd=r.base_fee_usd,
        per_kg_fee_usd=r.per_kg_fee_usd,
        customs_rate_pct=r.customs_rate_pct,
        estimated_days_min=r.estimated_days_min,
        estimated_days_max=r.estimated_days_max,
        currency_code=r.currency_code,
        currency_symbol=r.currency_symbol,
        decimal_places=r.decimal_places,
        default_locale=r.default_locale,
        fx_spread_pct=r.fx_spread_pct,
        is_active=r.is_active,
        local_hub_name=r.local_hub_name,
        local_hub_address=r.local_hub_address,
        local_support_whatsapp=r.local_support_whatsapp,
        payment_methods=list(r.payment_methods or []),
        is_market_ready=r.is_market_ready,
        market_verification_reference=r.market_verification_reference,
        market_verified_at=r.market_verified_at,
        market_verified_by_id=r.market_verified_by_id,
    )


@router.get("/shipping-rules", response_model=list[ShippingRuleOut])
async def list_shipping_rules(db: AsyncSession = Depends(get_db)) -> list[ShippingRuleOut]:
    rules = (
        (await db.execute(select(CountryShippingRule).order_by(CountryShippingRule.country_name))).scalars().all()
    )
    return [_shipping_rule_to_out(r) for r in rules]


@router.put("/shipping-rules", response_model=ShippingRuleOut)
async def upsert_shipping_rule(
    payload: UpsertShippingRuleRequest, db: AsyncSession = Depends(get_db), admin: User = Depends(require_admin)
) -> ShippingRuleOut:
    rule = await settings_service.upsert_shipping_rule(
        db,
        country_code=payload.country_code,
        country_name=payload.country_name,
        base_fee_usd=payload.base_fee_usd,
        per_kg_fee_usd=payload.per_kg_fee_usd,
        customs_rate_pct=payload.customs_rate_pct,
        estimated_days_min=payload.estimated_days_min,
        estimated_days_max=payload.estimated_days_max,
        currency_code=payload.currency_code,
        currency_symbol=payload.currency_symbol,
        decimal_places=payload.decimal_places,
        default_locale=payload.default_locale,
        fx_spread_pct=payload.fx_spread_pct,
        is_active=payload.is_active,
        local_hub_name=payload.local_hub_name,
        local_hub_address=payload.local_hub_address,
        local_support_whatsapp=payload.local_support_whatsapp,
        payment_methods=payload.payment_methods,
        actor_user_id=admin.id,
    )
    return _shipping_rule_to_out(rule)


@router.put("/shipping-rules/{country_code}/readiness", response_model=ShippingRuleOut)
async def update_market_readiness(
    country_code: str,
    payload: MarketReadinessUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> ShippingRuleOut:
    try:
        rule = await market_settings_service.set_market_readiness(
            db,
            country_code=country_code,
            ready=payload.ready,
            verification_reference=payload.verification_reference,
            actor_user_id=admin.id,
        )
    except market_settings_service.MarketReadinessError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _shipping_rule_to_out(rule)


def _tariff_to_out(tariff: CountryTariffRule) -> CountryTariffOut:
    return CountryTariffOut(
        id=str(tariff.id),
        country_code=tariff.country_code,
        hs_code=tariff.hs_code,
        duty_rate_pct=tariff.duty_rate_pct,
        import_vat_rate_pct=tariff.import_vat_rate_pct,
        other_levy_rate_pct=tariff.other_levy_rate_pct,
        source_reference=tariff.source_reference,
        valid_from=tariff.valid_from,
        valid_until=tariff.valid_until,
        verified_by_id=str(tariff.verified_by_id),
        updated_at=tariff.updated_at,
    )


@router.get("/tariff-rules", response_model=list[CountryTariffOut])
async def list_tariff_rules(
    country_code: str | None = None, db: AsyncSession = Depends(get_db)
) -> list[CountryTariffOut]:
    stmt = select(CountryTariffRule).order_by(
        CountryTariffRule.country_code, CountryTariffRule.hs_code, CountryTariffRule.valid_from.desc()
    )
    if country_code:
        stmt = stmt.where(CountryTariffRule.country_code == country_code.strip().upper())
    rows = (await db.execute(stmt)).scalars().all()
    return [_tariff_to_out(row) for row in rows]


@router.put("/tariff-rules", response_model=CountryTariffOut)
async def upsert_tariff_rule(
    payload: CountryTariffUpsert,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> CountryTariffOut:
    try:
        tariff = await market_settings_service.upsert_country_tariff(
            db,
            country_code=payload.country_code,
            hs_code=payload.hs_code,
            duty_rate_pct=payload.duty_rate_pct,
            import_vat_rate_pct=payload.import_vat_rate_pct,
            other_levy_rate_pct=payload.other_levy_rate_pct,
            source_reference=payload.source_reference,
            valid_from=payload.valid_from,
            valid_until=payload.valid_until,
            actor_user_id=admin.id,
        )
    except market_settings_service.MarketReadinessError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _tariff_to_out(tariff)


@router.delete("/shipping-rules/{country_code}", status_code=204)
async def delete_shipping_rule(
    country_code: str, db: AsyncSession = Depends(get_db), admin: User = Depends(require_admin)
) -> None:
    try:
        await settings_service.delete_shipping_rule(db, country_code, actor_user_id=admin.id)
    except settings_service.ShippingRuleNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
