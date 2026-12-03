import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalog import Product
from app.models.enums import ProductStatus
from app.models.pricing import CountryShippingRule, CountryTariffRule
from app.services.audit import log_audit


class MarketReadinessError(Exception):
    pass


async def get_current_tariff(
    db: AsyncSession, country_code: str, hs_code: str, *, as_of: date | None = None
) -> CountryTariffRule | None:
    effective_date = as_of or datetime.now(UTC).date()
    return await db.scalar(
        select(CountryTariffRule)
        .where(
            CountryTariffRule.country_code == country_code.strip().upper(),
            CountryTariffRule.hs_code == hs_code.strip(),
            CountryTariffRule.valid_from <= effective_date,
            or_(CountryTariffRule.valid_until.is_(None), CountryTariffRule.valid_until >= effective_date),
        )
        .order_by(CountryTariffRule.valid_from.desc())
        .limit(1)
    )


async def upsert_country_tariff(
    db: AsyncSession,
    *,
    country_code: str,
    hs_code: str,
    duty_rate_pct: Decimal,
    import_vat_rate_pct: Decimal,
    other_levy_rate_pct: Decimal,
    source_reference: str,
    valid_from: date,
    valid_until: date | None,
    actor_user_id: uuid.UUID,
) -> CountryTariffRule:
    normalized_code = country_code.strip().upper()
    normalized_hs = hs_code.strip()
    country = await db.scalar(
        select(CountryShippingRule).where(CountryShippingRule.country_code == normalized_code)
    )
    if country is None:
        raise MarketReadinessError(f"No country shipping rule configured for {normalized_code}.")
    tariff = await db.scalar(
        select(CountryTariffRule).where(
            CountryTariffRule.country_code == normalized_code,
            CountryTariffRule.hs_code == normalized_hs,
            CountryTariffRule.valid_from == valid_from,
        )
    )
    if tariff is None:
        tariff = CountryTariffRule(
            country_code=normalized_code,
            hs_code=normalized_hs,
            duty_rate_pct=duty_rate_pct,
            import_vat_rate_pct=import_vat_rate_pct,
            other_levy_rate_pct=other_levy_rate_pct,
            source_reference=source_reference.strip(),
            valid_from=valid_from,
            valid_until=valid_until,
            verified_by_id=actor_user_id,
        )
        db.add(tariff)
        action = "CREATE_COUNTRY_TARIFF_RULE"
    else:
        tariff.duty_rate_pct = duty_rate_pct
        tariff.import_vat_rate_pct = import_vat_rate_pct
        tariff.other_levy_rate_pct = other_levy_rate_pct
        tariff.source_reference = source_reference.strip()
        tariff.valid_until = valid_until
        tariff.verified_by_id = actor_user_id
        action = "UPDATE_COUNTRY_TARIFF_RULE"

    country.is_market_ready = False
    country.market_verified_at = None
    country.market_verified_by_id = None
    country.market_verification_reference = None
    await log_audit(
        db,
        user_id=actor_user_id,
        action=action,
        entity_type="CountryTariffRule",
        entity_id=f"{normalized_code}:{normalized_hs}:{valid_from.isoformat()}",
        metadata={"countryCode": normalized_code, "hsCode": normalized_hs},
    )
    await db.commit()
    await db.refresh(tariff)
    return tariff


async def set_market_readiness(
    db: AsyncSession,
    *,
    country_code: str,
    ready: bool,
    verification_reference: str | None,
    actor_user_id: uuid.UUID,
) -> CountryShippingRule:
    normalized_code = country_code.strip().upper()
    country = await db.scalar(
        select(CountryShippingRule).where(CountryShippingRule.country_code == normalized_code)
    )
    if country is None:
        raise MarketReadinessError(f"No country shipping rule configured for {normalized_code}.")

    if ready:
        if not country.is_active:
            raise MarketReadinessError("Enable the destination rule before marking the market ready.")
        if not country.local_hub_name or not country.local_hub_address or not country.local_support_whatsapp:
            raise MarketReadinessError("Set a verified local hub, address, and support contact first.")
        methods = country.payment_methods or []
        if not methods or any(
            not isinstance(method, dict) or not str(method.get("instructions", "")).strip()
            for method in methods
        ):
            raise MarketReadinessError("Every listed payment method needs verified customer instructions.")
        if not verification_reference or len(verification_reference.strip()) < 6:
            raise MarketReadinessError("Add a reference to the approved market readiness evidence.")

        products = list(
            (await db.execute(select(Product).where(Product.status == ProductStatus.PUBLISHED))).scalars().all()
        )
        missing_hs = [product.name for product in products if not product.customs_hs_code]
        if missing_hs:
            raise MarketReadinessError(
                "Assign an admin-reviewed HS code to every published product before market activation."
            )
        active_tariffs = list(
            (
                await db.execute(
                    select(CountryTariffRule).where(
                        CountryTariffRule.country_code == normalized_code,
                        CountryTariffRule.valid_from <= datetime.now(UTC).date(),
                        or_(CountryTariffRule.valid_until.is_(None), CountryTariffRule.valid_until >= datetime.now(UTC).date()),
                    )
                )
            ).scalars().all()
        )
        active_hs_codes = {tariff.hs_code for tariff in active_tariffs}
        if any(product.customs_hs_code not in active_hs_codes for product in products):
            raise MarketReadinessError("Add a current, sourced customs tariff for every published product HS code.")

        country.is_market_ready = True
        country.market_verification_reference = verification_reference.strip()
        country.market_verified_at = datetime.now(UTC)
        country.market_verified_by_id = actor_user_id
        action = "MARKET_READY_APPROVED"
    else:
        country.is_market_ready = False
        country.market_verification_reference = None
        country.market_verified_at = None
        country.market_verified_by_id = None
        action = "MARKET_READINESS_REVOKED"

    await log_audit(
        db,
        user_id=actor_user_id,
        action=action,
        entity_type="CountryShippingRule",
        entity_id=normalized_code,
        metadata={"countryCode": normalized_code, "ready": ready},
    )
    await db.commit()
    await db.refresh(country)
    return country
