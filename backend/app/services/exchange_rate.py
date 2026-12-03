"""Multi-currency USD -> African corridor exchange-rate engine.

Dual-Engine Conversion Architecture:
1. Real-Time API: Fetches live market USD -> {KES, XAF, XOF, GHS, GNF, ZAR, CDF}
   rates in one cached request (1-hour TTL) and applies currency spread.
2. Admin Configured Rate: Reads manual USD -> <CURRENCY> rate from exchange_rates.
3. Selection: Evaluates both and picks max(live_with_spread, admin_rate).
4. Exact Rounding: Honors each currency's decimal precision (0 or 2 decimal places).
"""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

import httpx
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.pricing import ExchangeRate

log = structlog.get_logger(__name__)

_LIVE_CACHE_TTL_SECONDS = 3600
_cached_rates: dict[str, Decimal] = {}
_cached_live_at: float = 0.0

_LIVE_FX_URL = "https://open.er-api.com/v6/latest/USD"

_DEFAULT_FALLBACK_RATES: dict[str, Decimal] = {
    "USD": Decimal("1.0000"),
    "KES": Decimal("130.0000"),
    "XAF": Decimal("610.0000"),
    "XOF": Decimal("610.0000"),
    "GHS": Decimal("15.8000"),
    "GNF": Decimal("8600.0000"),
    "ZAR": Decimal("18.2000"),
    "CDF": Decimal("2850.0000"),
}
_DEFAULT_SPREAD_PER_DOLLAR_KES = Decimal("4.00")


class ExchangeRateNotSetError(Exception):
    pass


class ExchangeRateUnavailableError(Exception):
    pass


async def _fetch_all_live_rates() -> dict[str, Decimal]:
    global _cached_rates, _cached_live_at

    now = time.time()
    if _cached_rates and (now - _cached_live_at) < _LIVE_CACHE_TTL_SECONDS:
        return _cached_rates

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(_LIVE_FX_URL)
            if resp.status_code == 200:
                raw_rates = resp.json().get("rates", {})
                parsed: dict[str, Decimal] = {}
                for code in _DEFAULT_FALLBACK_RATES:
                    val = raw_rates.get(code)
                    if val:
                        parsed[code] = Decimal(str(val)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
                if parsed:
                    _cached_rates = parsed
                    _cached_live_at = now
                    log.info("exchange_rate.live_fetched", currencies=len(parsed))
                    return _cached_rates
    except (httpx.HTTPError, ValueError, ArithmeticError, TypeError, KeyError) as exc:
        log.warning("exchange_rate.live_fetch_failed", error=str(exc))

    return _cached_rates or _DEFAULT_FALLBACK_RATES


async def fetch_live_usd_to_currency_rate(target_currency: str = "KES") -> Decimal:
    code = target_currency.strip().upper()
    if code == "USD":
        return Decimal("1.0000")
    rates = await _fetch_all_live_rates()
    rate = rates.get(code)
    if get_settings().app_env == "production":
        max_age = timedelta(hours=get_settings().exchange_rate_max_stale_hours)
        if rate is None or not _cached_live_at or (time.time() - _cached_live_at) > max_age.total_seconds():
            raise ExchangeRateUnavailableError(f"No current live exchange rate is available for {code}.")
        return rate
    return rate or _DEFAULT_FALLBACK_RATES.get(code, Decimal("1.0000"))


async def fetch_live_usd_to_kes_rate() -> Decimal:
    return (await fetch_live_usd_to_currency_rate("KES")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


async def get_admin_usd_to_currency_rate(db: AsyncSession, target_currency: str = "KES") -> Decimal:
    code = target_currency.strip().upper()
    if code == "USD":
        return Decimal("1.0000")
    rate = await db.scalar(
        select(ExchangeRate).where(
            ExchangeRate.base_currency == "USD",
            ExchangeRate.target_currency == code,
        )
    )
    if rate is None:
        if get_settings().app_env == "production":
            raise ExchangeRateUnavailableError(f"No admin exchange rate is configured for {code}.")
        return _DEFAULT_FALLBACK_RATES.get(code, Decimal("1.0000"))
    if get_settings().app_env == "production":
        max_age = timedelta(hours=get_settings().exchange_rate_max_stale_hours)
        updated_at = rate.updated_at
        if updated_at.tzinfo is None:
            updated_at = updated_at.replace(tzinfo=UTC)
        if datetime.now(UTC) - updated_at > max_age:
            raise ExchangeRateUnavailableError(f"The admin exchange rate for {code} is stale.")
    return Decimal(str(rate.rate))


async def get_admin_usd_to_kes_rate(db: AsyncSession) -> Decimal:
    return await get_admin_usd_to_currency_rate(db, "KES")


async def get_effective_usd_to_currency_rate(
    db: AsyncSession,
    target_currency: str = "KES",
    *,
    spread_pct: Decimal | None = None,
) -> tuple[Decimal, Decimal, Decimal, str]:
    code = target_currency.strip().upper()
    if code == "USD":
        one = Decimal("1.0000")
        return one, one, one, "USD_BASE"

    live_market_rate: Decimal | None
    try:
        live_market_rate = await fetch_live_usd_to_currency_rate(code)
    except ExchangeRateUnavailableError:
        live_market_rate = None
    if live_market_rate is None:
        live_with_spread = None
    elif code == "KES" and (spread_pct is None or spread_pct == 0):
        live_with_spread = (live_market_rate + _DEFAULT_SPREAD_PER_DOLLAR_KES).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    else:
        pct = spread_pct if spread_pct is not None else Decimal("3.00")
        live_with_spread = (live_market_rate * (Decimal(1) + pct / Decimal(100))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    try:
        admin_rate: Decimal | None = await get_admin_usd_to_currency_rate(db, code)
    except ExchangeRateUnavailableError:
        admin_rate = None
    if live_with_spread is None and admin_rate is None:
        raise ExchangeRateUnavailableError(f"No current exchange rate is available for {code}.")
    if admin_rate is None or (live_with_spread is not None and live_with_spread >= admin_rate):
        assert live_with_spread is not None
        effective_rate = live_with_spread
        selected_strategy = "LIVE_API_PLUS_SPREAD"
    else:
        assert admin_rate is not None
        effective_rate = admin_rate
        selected_strategy = "ADMIN_RATE"

    log.info(
        "exchange_rate.evaluated",
        currency=code,
        effective=str(effective_rate),
        live_with_spread=str(live_with_spread) if live_with_spread is not None else None,
        admin_rate=str(admin_rate) if admin_rate is not None else None,
        strategy=selected_strategy,
    )
    return effective_rate, live_with_spread or effective_rate, admin_rate or effective_rate, selected_strategy


async def get_effective_usd_to_kes_rate(
    db: AsyncSession,
) -> tuple[Decimal, Decimal, Decimal, str]:
    return await get_effective_usd_to_currency_rate(db, "KES", spread_pct=Decimal(0))


async def get_usd_to_kes_rate(db: AsyncSession) -> Decimal:
    effective_rate, _, _, _ = await get_effective_usd_to_kes_rate(db)
    return effective_rate


def convert_usd_to_currency(
    amount_usd: Decimal,
    rate: Decimal,
    *,
    decimal_places: int = 2,
    adjustment: Decimal = Decimal(0),
) -> Decimal:
    effective = rate + adjustment
    if decimal_places <= 0:
        whole = (amount_usd * effective).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        return whole.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    cents = int((amount_usd * effective * Decimal(100)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return (Decimal(cents) / Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def convert_usd_to_kes(
    amount_usd: Decimal,
    rate: Decimal,
    adjustment: Decimal = Decimal(0),
) -> Decimal:
    return convert_usd_to_currency(amount_usd, rate, decimal_places=2, adjustment=adjustment)
