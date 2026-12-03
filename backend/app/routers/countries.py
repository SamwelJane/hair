from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db
from app.models.pricing import CountryShippingRule
from app.schemas.countries import CountryOut
from app.services.exchange_rate import (
    ExchangeRateUnavailableError,
    get_effective_usd_to_currency_rate,
)

router = APIRouter(tags=["countries"])


@router.get("/countries", response_model=list[CountryOut])
async def list_active_countries(db: AsyncSession = Depends(get_db)) -> list[CountryOut]:
    """Lists active African destination corridors, currency config, hubs,
    local payment rails, and live effective USD -> local exchange rates."""
    rules = (
        await db.execute(
            select(CountryShippingRule)
            .where(CountryShippingRule.is_active.is_(True))
            .where(CountryShippingRule.is_market_ready.is_(True))
            .order_by(CountryShippingRule.country_name)
        )
    ).scalars().all()

    results: list[CountryOut] = []
    for r in rules:
        try:
            rate, _, _, _ = await get_effective_usd_to_currency_rate(
                db, r.currency_code, spread_pct=r.fx_spread_pct
            )
        except ExchangeRateUnavailableError as exc:
            raise HTTPException(status_code=503, detail="Destination pricing is temporarily unavailable.") from exc
        results.append(
            CountryOut(
                country_code=r.country_code,
                country_name=r.country_name,
                flag_code=r.flag_code or r.country_code,
                currency_code=r.currency_code,
                currency_symbol=r.currency_symbol,
                decimal_places=r.decimal_places,
                default_locale=r.default_locale,
                exchange_rate=rate,
                base_fee_usd=r.base_fee_usd,
                per_kg_fee_usd=r.per_kg_fee_usd,
                customs_rate_pct=r.customs_rate_pct,
                estimated_days_min=r.estimated_days_min,
                estimated_days_max=r.estimated_days_max,
                local_hub_name=r.local_hub_name,
                local_hub_address=r.local_hub_address,
                local_support_whatsapp=r.local_support_whatsapp,
                payment_methods=list(r.payment_methods or []),
            )
        )
    return results
