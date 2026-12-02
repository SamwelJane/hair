from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db
from app.models.enums import OrderStatus, PackageStatus
from app.models.external_shipments import ExternalShipment
from app.models.orders import Order, OrderStatusHistory
from app.models.packages import Package
from app.models.package_legs import PackageConsolidationLeg
from app.models.consolidation import Consolidation
from app.models.warehouse import Warehouse
from app.models.tracking_events import TrackingEvent
from app.schemas.tracking import (
    DeliveryEstimateOut,
    PublicTrackingOut,
    TrackingEventOut,
    TrackingPackageOut,
    TrackingRouteLegOut,
)
from app.services.country_catalog import COUNTRY_DEFAULTS_MAP
from app.services.shipping_estimator import get_delivery_estimate

router = APIRouter(tags=["tracking"])

_COMMERCIAL_MILESTONE_LABELS: dict[OrderStatus, tuple[str, str]] = {
    OrderStatus.PENDING_PAYMENT: ("Order Placed", "Hiar Business Store"),
    OrderStatus.PAID: ("Payment Confirmed", "Nairobi"),
    OrderStatus.SENT_TO_SUPPLIER: ("Dispatched to Vietnam Factory", "Hanoi, Vietnam"),
    OrderStatus.SUPPLIER_PROCESSING: ("Hair In Production", "Vietnam"),
    OrderStatus.READY_FOR_PICKUP: ("Ready for Warehouse Drop-off", "Vietnam"),
    OrderStatus.RECEIVED_AT_OFFICE: ("Received at Cherubim Warehouse", "Vietnam"),
    OrderStatus.SHIPPED_INTERNATIONALLY: ("Departed Vietnam", "Hanoi / Air Freight"),
    OrderStatus.IN_TRANSIT: ("In Transit to Kenya", "Nairobi, Kenya"),
    OrderStatus.DELIVERED: ("Delivered to Customer", "Kenya"),
    OrderStatus.CANCELLED: ("Order Cancelled", "Hiar Business"),
}

_PACKAGE_PROGRESSION = [
    PackageStatus.EXPECTED,
    PackageStatus.RECEIVED,
    PackageStatus.READY_FOR_CONSOLIDATION,
    PackageStatus.CONSOLIDATED,
    PackageStatus.IN_TRANSIT,
    PackageStatus.AT_CUSTOMS_KENYA,
    PackageStatus.AT_TRANSIT_HUB,
    PackageStatus.AWAITING_CUSTOMS,
    PackageStatus.READY_FOR_DELIVERY,
    PackageStatus.DELIVERED,
]


def _combined_status(order: Order | None, packages: list[Package]) -> str:
    if any(p.status == PackageStatus.EXCEPTION for p in packages):
        return PackageStatus.EXCEPTION.value
    if not packages:
        return order.status.value if order else PackageStatus.RECEIVED.value
    least_advanced = min(packages, key=lambda p: _PACKAGE_PROGRESSION.index(p.status))
    return least_advanced.status.value


@router.get("/track/{tracking_number}", response_model=PublicTrackingOut)
async def track_shipment(tracking_number: str, db: AsyncSession = Depends(get_db)) -> PublicTrackingOut:
    order = await db.scalar(select(Order).where(Order.tracking_number == tracking_number))
    external_shipment = None
    if order is None:
        external_shipment = await db.scalar(
            select(ExternalShipment).where(ExternalShipment.tracking_number == tracking_number)
        )
    if order is None and external_shipment is None:
        raise HTTPException(status_code=404, detail="Tracking number not found.")

    if order is not None:
        packages = (await db.execute(select(Package).where(Package.order_id == order.id))).scalars().all()
    else:
        assert external_shipment is not None
        packages = (
            (await db.execute(select(Package).where(Package.external_shipment_id == external_shipment.id)))
            .scalars()
            .all()
        )

    event_conditions: list[ColumnElement[bool]] = (
        [TrackingEvent.package_id.in_([p.id for p in packages])] if packages else []
    )
    if order is not None:
        event_conditions.append(TrackingEvent.order_id == order.id)
    if external_shipment is not None:
        event_conditions.append(TrackingEvent.external_shipment_id == external_shipment.id)
    events = (
        (await db.execute(select(TrackingEvent).where(or_(*event_conditions)).order_by(TrackingEvent.occurred_at)))
        .scalars()
        .all()
        if event_conditions
        else []
    )

    event_outs: list[TrackingEventOut] = [
        TrackingEventOut(id=e.id, label=e.label, location=e.location, note=e.note, occurred_at=e.occurred_at)
        for e in events
    ]
    existing_labels = {e.label for e in events}

    if order is not None:
        history_rows = (
            (
                await db.execute(
                    select(OrderStatusHistory)
                    .where(OrderStatusHistory.order_id == order.id)
                    .order_by(OrderStatusHistory.created_at)
                )
            )
            .scalars()
            .all()
        )
        dest_cfg = COUNTRY_DEFAULTS_MAP.get(order.shipping_country.upper())
        dest_country_name = str(dest_cfg["country_name"]) if dest_cfg else order.shipping_country
        dest_city = str(dest_cfg["local_hub_name"]).split(" ")[0] if dest_cfg else dest_country_name
        for h in history_rows:
            default_location: str | None
            if h.to_status == OrderStatus.IN_TRANSIT:
                label, default_location = f"In Transit to {dest_country_name}", dest_country_name
            elif h.to_status == OrderStatus.DELIVERED:
                label, default_location = "Delivered to Customer", dest_country_name
            elif h.to_status == OrderStatus.PAID:
                label, default_location = "Payment Confirmed", dest_city
            else:
                label, default_location = _COMMERCIAL_MILESTONE_LABELS.get(
                    h.to_status, (h.to_status.value.replace("_", " ").title(), None)
                )
            if label in existing_labels:
                continue
            existing_labels.add(label)
            event_outs.append(
                TrackingEventOut(
                    id=h.id,
                    label=label,
                    location=default_location,
                    note=h.note,
                    occurred_at=h.created_at,
                )
            )
        event_outs.sort(key=lambda item: item.occurred_at)

    delivery_estimate = None
    dest_country = (
        order.shipping_country
        if order is not None
        else (external_shipment.destination_country_code if external_shipment is not None else "KE")
    )
    estimate = await get_delivery_estimate(db, dest_country)
    if estimate is not None:
        delivery_estimate = DeliveryEstimateOut(min_days=estimate.min_days, max_days=estimate.max_days)

    route_legs: list[TrackingRouteLegOut] = []
    if packages:
        leg_rows = (await db.execute(
            select(PackageConsolidationLeg, Consolidation, Warehouse)
            .join(Consolidation, Consolidation.id == PackageConsolidationLeg.consolidation_id)
            .join(Warehouse, Warehouse.id == Consolidation.origin_warehouse_id)
            .where(PackageConsolidationLeg.package_id.in_([p.id for p in packages]))
            .order_by(PackageConsolidationLeg.package_id, PackageConsolidationLeg.sequence)
        )).all()
        package_by_id = {p.id: p for p in packages}
        for leg, consolidation, origin in leg_rows:
            route_legs.append(TrackingRouteLegOut(
                package_code=package_by_id[leg.package_id].package_code,
                sequence=leg.sequence,
                from_country_code=origin.country.upper(),
                to_country_code=consolidation.destination_country_code.upper(),
                handling_mode=leg.handling_mode,
                status=consolidation.status.value,
            ))

    return PublicTrackingOut(
        tracking_number=tracking_number,
        status=_combined_status(order, list(packages)),
        packages=[TrackingPackageOut(package_code=p.package_code, status=p.status.value, qc_status=p.qc_status.value) for p in packages],
        destination_country_code=dest_country.upper(),
        route_legs=route_legs,
        events=event_outs,
        delivery_estimate=delivery_estimate,
    )
