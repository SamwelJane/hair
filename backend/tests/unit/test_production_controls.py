import time
from decimal import Decimal

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core import rate_limit as rate_limit_module
from app.core.config import Settings
from app.services import exchange_rate


class OfflineRedis:
    async def eval(self, *_args, **_kwargs):  # type: ignore[no-untyped-def]
        raise RedisConnectionError("Redis unavailable")


@pytest.mark.asyncio
async def test_rate_limit_fails_closed_in_production_when_redis_is_down(monkeypatch):
    monkeypatch.setattr(rate_limit_module, "_redis_client", lambda: OfflineRedis())
    monkeypatch.setattr(rate_limit_module.settings, "app_env", "production")

    assert await rate_limit_module.rate_limit("test-prod-key", limit=2, window_seconds=60) is False


@pytest.mark.asyncio
async def test_rate_limit_uses_memory_fallback_only_outside_production(monkeypatch):
    monkeypatch.setattr(rate_limit_module, "_redis_client", lambda: OfflineRedis())
    monkeypatch.setattr(rate_limit_module.settings, "app_env", "test")
    rate_limit_module.clear_memory_rate_limits()

    assert await rate_limit_module.rate_limit("test-memory-key", limit=1, window_seconds=60) is True
    assert await rate_limit_module.rate_limit("test-memory-key", limit=1, window_seconds=60) is False
    rate_limit_module.clear_memory_rate_limits()


@pytest.mark.asyncio
async def test_production_rejects_stale_live_fx(monkeypatch):
    async def old_rate_data():
        return {"KES": Decimal("130.0000")}

    monkeypatch.setattr(exchange_rate, "_fetch_all_live_rates", old_rate_data)
    monkeypatch.setattr(exchange_rate, "_cached_live_at", time.time() - 25 * 60 * 60)
    monkeypatch.setattr(
        exchange_rate,
        "get_settings",
        lambda: Settings(_env_file=None, app_env="production", exchange_rate_max_stale_hours=24),
    )

    with pytest.raises(exchange_rate.ExchangeRateUnavailableError, match="No current live exchange rate"):
        await exchange_rate.fetch_live_usd_to_currency_rate("KES")


def test_exchange_rate_staleness_window_is_bounded():
    with pytest.raises(RuntimeError, match="between 1 and 168"):
        Settings(_env_file=None, exchange_rate_max_stale_hours=169).validate_production_secrets()
