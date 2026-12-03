from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.pricing import CountryShippingRule
from app.schemas.pricing import CheckoutSummaryRequest, PriceBreakdownOut, PriceCalculateRequest
from app.services import cart_breakdown as cart_breakdown_service
from app.services.country_catalog import (
    COUNTRY_DEFAULTS_MAP,
    MarketNotReadyError,
    get_checkout_country_rule,
)
from app.services.exchange_rate import (
    ExchangeRateUnavailableError,
    convert_usd_to_currency,
    get_effective_usd_to_currency_rate,
    get_effective_usd_to_kes_rate,
)

router = APIRouter(tags=["pricing"])


async def _build_breakdown_out(db: AsyncSession, country_code: str, breakdown) -> PriceBreakdownOut:  # type: ignore[no-untyped-def]
    code = country_code.strip().upper()
    rule = await db.scalar(select(CountryShippingRule).where(CountryShippingRule.country_code == code))
    default_cfg = COUNTRY_DEFAULTS_MAP.get(code)
    currency_code = rule.currency_code if rule else str(default_cfg["currency_code"]) if default_cfg else "KES"
    currency_symbol = rule.currency_symbol if rule else str(default_cfg["currency_symbol"]) if default_cfg else "KSh"
    decimal_places = rule.decimal_places if rule else int(default_cfg["decimal_places"]) if default_cfg else 0
    spread_pct = rule.fx_spread_pct if rule else Decimal(0)

    effective_rate, _, _, _ = await get_effective_usd_to_currency_rate(
        db, currency_code, spread_pct=spread_pct
    )
    total_amount_local = convert_usd_to_currency(
        breakdown.total_amount_usd, effective_rate, decimal_places=decimal_places
    )
    if currency_code == "KES":
        total_amount_kes = total_amount_local
    else:
        kes_rate, _, _, _ = await get_effective_usd_to_kes_rate(db)
        total_amount_kes = convert_usd_to_currency(breakdown.total_amount_usd, kes_rate, decimal_places=0)

    return PriceBreakdownOut(
        subtotal_usd=breakdown.subtotal_usd,
        shipping_fee_usd=breakdown.shipping_fee_usd,
        packaging_fee_usd=breakdown.packaging_fee_usd,
        handling_fee_usd=breakdown.handling_fee_usd,
        customs_estimate_usd=breakdown.customs_estimate_usd,
        customs_duty_estimate_usd=breakdown.customs_duty_estimate_usd,
        import_vat_estimate_usd=breakdown.import_vat_estimate_usd,
        other_levy_estimate_usd=breakdown.other_levy_estimate_usd,
        discount_usd=breakdown.discount_usd,
        total_amount_usd=breakdown.total_amount_usd,
        total_weight_grams=breakdown.total_weight_grams,
        total_amount_kes=total_amount_kes,
        effective_exchange_rate=effective_rate,
        currency_code=currency_code,
        currency_symbol=currency_symbol,
        decimal_places=decimal_places,
        total_amount_local=total_amount_local,
    )


@router.post("/checkout/summary", response_model=PriceBreakdownOut)
async def checkout_summary(payload: CheckoutSummaryRequest, db: AsyncSession = Depends(get_db)) -> PriceBreakdownOut:
    try:
        await get_checkout_country_rule(db, payload.country_code)
    except MarketNotReadyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        result = await cart_breakdown_service.calculate_cart_breakdown(
            db,
            [
                cart_breakdown_service.CartLineInput(
                    product_id=item.product_id, variant_id=item.variant_id, quantity=item.quantity
                )
                for item in payload.items
            ],
            payload.country_code,
            payload.discount_code,
        )
    except (
        cart_breakdown_service.ShippingRuleNotFoundError,
        cart_breakdown_service.ProductNotFoundError,
        cart_breakdown_service.CartValidationError,
    ) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        return await _build_breakdown_out(db, payload.country_code, result.breakdown)
    except ExchangeRateUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Checkout pricing is temporarily unavailable.") from exc


@router.post("/pricing/calculate", response_model=PriceBreakdownOut)
async def calculate_single_product_price(
    payload: PriceCalculateRequest, db: AsyncSession = Depends(get_db)
) -> PriceBreakdownOut:
    """Single product/variant landed-cost preview - shares canonical cart breakdown logic."""
    try:
        await get_checkout_country_rule(db, payload.country_code)
    except MarketNotReadyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        result = await cart_breakdown_service.calculate_cart_breakdown(
            db,
            [
                cart_breakdown_service.CartLineInput(
                    product_id=payload.product_id, variant_id=payload.variant_id, quantity=payload.quantity
                )
            ],
            payload.country_code,
            payload.discount_code,
        )
    except cart_breakdown_service.ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (
        cart_breakdown_service.ShippingRuleNotFoundError,
        cart_breakdown_service.CartValidationError,
    ) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        return await _build_breakdown_out(db, payload.country_code, result.breakdown)
    except ExchangeRateUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Checkout pricing is temporarily unavailable.") from exc
