from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.external_shipments import ExternalShipment
from app.models.orders import Order
from app.services.order_numbering import random_suffix


class TrackingNumberGenerationError(Exception):
    pass


async def _is_taken(db: AsyncSession, candidate: str) -> bool:
    order_hit = await db.scalar(select(Order.id).where(Order.tracking_number == candidate))
    if order_hit is not None:
        return True
    external_hit = await db.scalar(select(ExternalShipment.id).where(ExternalShipment.tracking_number == candidate))
    return external_hit is not None


async def generate_order_tracking_number(db: AsyncSession, country_code: str = "KE") -> str:
    """Generates the immutable, customer-facing tracking number for a
    platform order (e.g. VNKE-YYYYMMDD-XXXXXX or VNCM-YYYYMMDD-XXXXXX)."""
    cc = (country_code or "KE").strip().upper()[:2] or "KE"
    date_part = datetime.now(UTC).strftime("%Y%m%d")

    for _ in range(5):
        candidate = f"VN{cc}-{date_part}-{random_suffix(6)}"
        if not await _is_taken(db, candidate):
            return candidate

    raise TrackingNumberGenerationError("Failed to generate a unique tracking number after 5 attempts.")


async def generate_external_shipment_tracking_number(db: AsyncSession, country_code: str = "KE") -> str:
    """Generates the immutable tracking number for an off-platform external
    shipment (e.g. VNKE-EXT-YYYYMMDD-XXXXXX or VNCM-EXT-YYYYMMDD-XXXXXX)."""
    cc = (country_code or "KE").strip().upper()[:2] or "KE"
    date_part = datetime.now(UTC).strftime("%Y%m%d")

    for _ in range(5):
        candidate = f"VN{cc}-EXT-{date_part}-{random_suffix(6)}"
        if not await _is_taken(db, candidate):
            return candidate

    raise TrackingNumberGenerationError("Failed to generate a unique tracking number after 5 attempts.")
