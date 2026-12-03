import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.consolidation import Consolidation
from app.models.customs import CustomsDeclaration
from app.models.enums import (
    ConsolidationStatus,
    CustomsStatus,
    OpsExceptionSeverity,
    OpsExceptionStatus,
    OpsExceptionType,
    PackageStatus,
)
from app.models.exceptions import OpsException
from app.models.external_shipments import ExternalShipment
from app.models.orders import Order, OrderItem
from app.models.package_legs import PackageConsolidationLeg
from app.models.packages import Package
from app.models.warehouse import Warehouse
from app.services.audit import log_audit
from app.services.country_catalog import COUNTRY_DEFAULTS_MAP
from app.services.notifications.whatsapp import (
    customer_departed_vietnam_whatsapp_message,
    send_whatsapp,
)
from app.services.order_numbering import random_suffix
from app.services.order_state_machine import sync_order_status_from_packages
from app.services.packages import get_primary_vn_warehouse
from app.services.tracking_events import add_event


class ConsolidationNotFoundError(Exception):
    pass


class WarehouseNotFoundError(Exception):
    pass


class PackageNotFoundError(Exception):
    pass


class PackageNotEligibleError(Exception):
    pass


class PackageAlreadyAssignedError(Exception):
    pass


class ConsolidationNotOpenError(Exception):
    pass


class EmptyConsolidationError(Exception):
    pass


class InvalidConsolidationTransitionError(Exception):
    pass


def _destination_country_name(country_code: str) -> str:
    cfg = COUNTRY_DEFAULTS_MAP.get(country_code.strip().upper())
    return str(cfg["country_name"]) if cfg else country_code.strip().upper()


async def generate_consolidation_code(db: AsyncSession, origin_country: str) -> str:
    date_part = datetime.now(UTC).strftime("%Y%m%d")
    for _ in range(5):
        candidate = f"CON-{origin_country}-{date_part}-{random_suffix(4)}"
        existing = await db.scalar(select(Consolidation.id).where(Consolidation.consolidation_code == candidate))
        if existing is None:
            return candidate
    raise RuntimeError("Failed to generate a unique consolidation code after 5 attempts.")


async def generate_shipment_code(db: AsyncSession, origin_country_code: str = "VN", destination_country_code: str = "KE") -> str:
    origin = origin_country_code.strip().upper()
    cc = destination_country_code.strip().upper()
    for _ in range(5):
        candidate = f"SHP-{origin}{cc}-{random_suffix(6)}"
        existing = await db.scalar(select(Consolidation.id).where(Consolidation.shipment_code == candidate))
        if existing is None:
            return candidate
    raise RuntimeError("Failed to generate a unique shipment code after 5 attempts.")


async def _recompute_totals(db: AsyncSession, consolidation: Consolidation) -> None:
    packages = (
        await db.execute(select(Package).where(Package.consolidation_id == consolidation.id))
    ).scalars().all()
    consolidation.total_weight_grams = sum((p.weight_grams or 0) for p in packages)
    consolidation.total_volume_cbm = sum((p.volume_cbm for p in packages if p.volume_cbm is not None), Decimal(0))

    # Populate commercial declared value automatically from member orders
    order_ids = {p.order_id for p in packages if p.order_id is not None}
    declared_value = Decimal(0)
    if order_ids:
        orders = (
            await db.execute(
                select(Order).where(Order.id.in_(order_ids)).options(
                    selectinload(Order.items).selectinload(OrderItem.product),
                    selectinload(Order.supplier_orders),
                )
            )
        ).scalars().all()
        order_map = {o.id: o for o in orders}
        counted_full_orders: set[uuid.UUID] = set()
        for pkg in packages:
            if pkg.order_id is None:
                continue
            order = order_map.get(pkg.order_id)
            if order is None:
                continue
            if pkg.supplier_order_id is not None:
                so = next((s for s in order.supplier_orders if s.id == pkg.supplier_order_id), None)
                if so is not None:
                    declared_value += sum(
                        (item.line_total_usd for item in order.items if item.product.supplier_id == so.supplier_id),
                        Decimal(0),
                    )
                    continue
            if order.id not in counted_full_orders:
                counted_full_orders.add(order.id)
                declared_value += Decimal(order.subtotal_usd)
    consolidation.declared_value_usd = declared_value.quantize(Decimal("0.01")) if declared_value > 0 else Decimal("0.00")


async def create_consolidation(
    db: AsyncSession,
    *,
    origin_warehouse_id: uuid.UUID | None,
    destination_warehouse_id: uuid.UUID | None,
    destination_country_code: str = "KE",
    freight_method: str | None,
    freight_provider: str | None,
    actor_user_id: uuid.UUID,
) -> Consolidation:
    origin: Warehouse
    if origin_warehouse_id is None:
        origin = await get_primary_vn_warehouse(db)
    else:
        found = await db.get(Warehouse, origin_warehouse_id)
        if found is None:
            raise WarehouseNotFoundError(f"Warehouse {origin_warehouse_id} not found.")
        origin = found
    cc = destination_country_code.strip().upper()
    destination = await db.get(Warehouse, destination_warehouse_id) if destination_warehouse_id is not None else None
    if destination_warehouse_id is not None and destination is None:
        raise WarehouseNotFoundError(f"Warehouse {destination_warehouse_id} not found.")
    if destination is not None and destination.country.upper() != cc:
        raise PackageNotEligibleError("Destination warehouse country must match the consolidation destination country.")
    consolidation = Consolidation(
        consolidation_code=await generate_consolidation_code(db, origin.country),
        origin_warehouse_id=origin.id,
        destination_warehouse_id=destination_warehouse_id,
        destination_country_code=cc,
        freight_method=freight_method,
        freight_provider=freight_provider,
    )
    db.add(consolidation)
    await db.flush()

    await log_audit(
        db,
        user_id=actor_user_id,
        action="CREATE_CONSOLIDATION",
        entity_type="Consolidation",
        entity_id=str(consolidation.id),
        metadata={"originWarehouseId": str(origin.id), "destinationCountryCode": cc},
    )
    await db.commit()
    await db.refresh(consolidation)
    return consolidation


async def _package_destination_country(db: AsyncSession, package: Package) -> str:
    if package.order_id is not None:
        order = await db.get(Order, package.order_id)
        if order is not None and order.shipping_country:
            return order.shipping_country.strip().upper()
    if package.external_shipment_id is not None:
        ext = await db.get(ExternalShipment, package.external_shipment_id)
        if ext is not None and ext.destination_country_code:
            return ext.destination_country_code.strip().upper()
    return "KE"


async def add_package(
    db: AsyncSession, *, consolidation_id: uuid.UUID, package_id: uuid.UUID,
    actor_user_id: uuid.UUID, handling_mode: str | None = None,
) -> Consolidation:
    consolidation = await db.get(Consolidation, consolidation_id)
    if consolidation is None:
        raise ConsolidationNotFoundError(f"Consolidation {consolidation_id} not found.")
    if consolidation.status != ConsolidationStatus.OPEN:
        raise ConsolidationNotOpenError("This consolidation is no longer accepting packages.")

    package = await db.get(Package, package_id)
    if package is None:
        raise PackageNotFoundError(f"Package {package_id} not found.")
    previous = await db.get(Consolidation, package.consolidation_id) if package.consolidation_id else None
    is_onward_leg = previous is not None and previous.status in (ConsolidationStatus.ARRIVED, ConsolidationStatus.CLOSED)
    if package.consolidation_id is not None and not is_onward_leg:
        raise PackageAlreadyAssignedError("This package is already assigned to an active consolidation.")
    if package.status not in (PackageStatus.READY_FOR_CONSOLIDATION, PackageStatus.AT_TRANSIT_HUB):
        raise PackageNotEligibleError(
            f"Package must be ready at a warehouse or transit hub - it is currently {package.status.value}."
        )
    origin = await db.get(Warehouse, consolidation.origin_warehouse_id)
    if origin is None:
        raise WarehouseNotFoundError(f"Origin warehouse {consolidation.origin_warehouse_id} not found.")
    if is_onward_leg and previous is not None and previous.destination_country_code != origin.country.upper():
        raise PackageNotEligibleError("The next leg must start at the previous leg's destination country hub.")
    if not is_onward_leg and package.warehouse_id is not None:
        parcel_warehouse = await db.get(Warehouse, package.warehouse_id)
        if parcel_warehouse is not None and parcel_warehouse.country.upper() != origin.country.upper():
            raise PackageNotEligibleError("The leg origin must match the parcel's current warehouse country.")
    pkg_country = await _package_destination_country(db, package)
    final_stop = pkg_country == consolidation.destination_country_code
    mode = "FINAL_IMPORT" if final_stop else (handling_mode or "TRANSIT")
    if final_stop and handling_mode == "TRANSIT":
        raise PackageNotEligibleError("A parcel at its final destination must complete import clearance.")
    if not final_stop and mode not in ("TRANSIT", "IMPORT_REEXPORT"):
        raise PackageNotEligibleError("Intermediate stops must use TRANSIT or IMPORT_REEXPORT handling.")

    prior_legs = (await db.execute(select(PackageConsolidationLeg).where(
        PackageConsolidationLeg.package_id == package.id
    ).order_by(PackageConsolidationLeg.sequence.desc()))).scalars().first()

    package.consolidation_id = consolidation.id
    package.warehouse_id = origin.id
    package.status = PackageStatus.CONSOLIDATED
    db.add(PackageConsolidationLeg(
        package_id=package.id, consolidation_id=consolidation.id,
        sequence=(prior_legs.sequence + 1) if prior_legs else 1, handling_mode=mode,
    ))
    await db.flush()
    await _recompute_totals(db, consolidation)

    await add_event(
        db, package_id=package.id, label="Assigned to shipment leg",
        note=f"Added to consolidation {consolidation.consolidation_code}", actor_user_id=actor_user_id,
    )
    await log_audit(
        db, user_id=actor_user_id, action="ADD_PACKAGE_TO_CONSOLIDATION", entity_type="Consolidation",
        entity_id=str(consolidation.id), metadata={"packageId": str(package.id)},
    )
    await db.commit()
    await db.refresh(consolidation)
    return consolidation


async def remove_package(db: AsyncSession, *, consolidation_id: uuid.UUID, package_id: uuid.UUID, actor_user_id: uuid.UUID) -> Consolidation:
    consolidation = await db.get(Consolidation, consolidation_id)
    if consolidation is None:
        raise ConsolidationNotFoundError(f"Consolidation {consolidation_id} not found.")
    if consolidation.status != ConsolidationStatus.OPEN:
        raise ConsolidationNotOpenError("Packages cannot be removed once the consolidation is no longer open.")

    package = await db.get(Package, package_id)
    if package is None or package.consolidation_id != consolidation.id:
        raise PackageNotFoundError("This package is not part of this consolidation.")

    leg = await db.scalar(select(PackageConsolidationLeg).where(
        PackageConsolidationLeg.package_id == package.id,
        PackageConsolidationLeg.consolidation_id == consolidation.id,
    ))
    if leg is not None:
        await db.delete(leg)
    package.consolidation_id = None
    package.status = PackageStatus.READY_FOR_CONSOLIDATION
    await db.flush()
    await _recompute_totals(db, consolidation)

    await log_audit(
        db, user_id=actor_user_id, action="REMOVE_PACKAGE_FROM_CONSOLIDATION", entity_type="Consolidation",
        entity_id=str(consolidation.id), metadata={"packageId": str(package.id)},
    )
    await db.commit()
    await db.refresh(consolidation)
    return consolidation


async def mark_ready_for_export(db: AsyncSession, *, consolidation_id: uuid.UUID, actor_user_id: uuid.UUID) -> Consolidation:
    consolidation = await db.get(Consolidation, consolidation_id, options=[selectinload(Consolidation.packages)])
    if consolidation is None:
        raise ConsolidationNotFoundError(f"Consolidation {consolidation_id} not found.")
    if consolidation.status != ConsolidationStatus.OPEN:
        raise InvalidConsolidationTransitionError(f"Cannot mark ready for export from status {consolidation.status.value}.")
    if not consolidation.packages:
        raise EmptyConsolidationError("Cannot mark an empty consolidation ready for export.")

    consolidation.status = ConsolidationStatus.READY_FOR_EXPORT
    await log_audit(
        db, user_id=actor_user_id, action="CONSOLIDATION_READY_FOR_EXPORT", entity_type="Consolidation",
        entity_id=str(consolidation.id), metadata={"packageCount": len(consolidation.packages)},
    )
    await db.commit()
    await db.refresh(consolidation)
    return consolidation


async def mark_departed(db: AsyncSession, *, consolidation_id: uuid.UUID, actor_user_id: uuid.UUID) -> Consolidation:
    """Locks the consolidation - packages already can't be added/removed once
    it leaves OPEN, but this is the point of no return for the batch itself
    (spec section 16: "A package already assigned to a closed/departed
    consolidation must not accidentally be added to another consolidation")."""
    consolidation = await db.get(Consolidation, consolidation_id, options=[selectinload(Consolidation.packages)])
    if consolidation is None:
        raise ConsolidationNotFoundError(f"Consolidation {consolidation_id} not found.")
    if consolidation.status != ConsolidationStatus.READY_FOR_EXPORT:
        raise InvalidConsolidationTransitionError(f"Cannot mark departed from status {consolidation.status.value}.")

    consolidation.status = ConsolidationStatus.DEPARTED
    consolidation.departure_date = datetime.now(UTC)
    origin = await db.get(Warehouse, consolidation.origin_warehouse_id)
    origin_name = origin.country.upper() if origin else "Origin hub"
    destination_name = _destination_country_name(consolidation.destination_country_code)
    for package in consolidation.packages:
        package.status = PackageStatus.IN_TRANSIT
        await add_event(
            db, package_id=package.id, label=f"Departed {origin_name} en route to {destination_name}",
            location=origin_name, actor_user_id=actor_user_id,
        )

    await log_audit(
        db, user_id=actor_user_id, action="CONSOLIDATION_DEPARTED", entity_type="Consolidation",
        entity_id=str(consolidation.id), metadata={"packageCount": len(consolidation.packages)},
    )
    await db.commit()
    await db.refresh(consolidation)

    order_ids = sorted({p.order_id for p in consolidation.packages if p.order_id is not None}, key=str)
    for oid in order_ids:
        await sync_order_status_from_packages(db, oid, actor_user_id=actor_user_id)

    # The established dispatch notification is specific to the origin leg.
    notified_phones: set[str] = set()
    for package in (consolidation.packages if origin_name == "VN" else []):
        if package.order_id is not None:
            order = await db.get(Order, package.order_id, options=[selectinload(Order.user)])
            if order:
                phone = (order.shipping_address or {}).get("phone") if isinstance(order.shipping_address, dict) else None
                if not phone and order.user:
                    phone = order.user.phone
                if phone and phone not in notified_phones:
                    notified_phones.add(phone)
                    lang = order.user.preferred_locale if order.user else "en"
                    await send_whatsapp(
                        phone,
                        customer_departed_vietnam_whatsapp_message(
                            order_number=order.order_number,
                            country_name=_destination_country_name(order.shipping_country),
                            lang=lang,
                        ),
                    )
        elif package.external_shipment_id is not None:
            shipment = await db.get(ExternalShipment, package.external_shipment_id)
            if (
                shipment
                and shipment.customer_phone
                and not shipment.privacy_restricted
                and shipment.customer_phone not in notified_phones
            ):
                notified_phones.add(shipment.customer_phone)
                ext_cc = shipment.destination_country_code or "KE"
                ext_cfg = COUNTRY_DEFAULTS_MAP.get(ext_cc.upper())
                await send_whatsapp(
                    shipment.customer_phone,
                    customer_departed_vietnam_whatsapp_message(
                        order_number=shipment.tracking_number,
                        country_name=_destination_country_name(ext_cc),
                        lang=str(ext_cfg["default_locale"]) if ext_cfg else "en",
                    ),
                )

    return consolidation



async def mark_in_transit(
    db: AsyncSession,
    *,
    consolidation_id: uuid.UUID,
    carrier: str | None,
    carrier_tracking_reference: str | None,
    current_location: str | None,
    actor_user_id: uuid.UUID,
) -> Consolidation:
    """Confirms the carrier has taken the batch and it's now formally an
    international shipment leg - generates the distinct SHP-VNKE-######
    identifier at this point (spec section 6), separate from the
    CON-VN-###### consolidation code used internally at the warehouse."""
    consolidation = await db.get(Consolidation, consolidation_id, options=[selectinload(Consolidation.packages)])
    if consolidation is None:
        raise ConsolidationNotFoundError(f"Consolidation {consolidation_id} not found.")
    if consolidation.status != ConsolidationStatus.DEPARTED:
        raise InvalidConsolidationTransitionError(f"Cannot mark in transit from status {consolidation.status.value}.")

    country_name = _destination_country_name(consolidation.destination_country_code)
    origin = await db.get(Warehouse, consolidation.origin_warehouse_id)
    consolidation.status = ConsolidationStatus.IN_TRANSIT
    consolidation.shipment_code = await generate_shipment_code(
        db, origin.country if origin else "VN", consolidation.destination_country_code
    )
    consolidation.carrier = carrier
    consolidation.carrier_tracking_reference = carrier_tracking_reference
    consolidation.current_location = current_location

    for package in consolidation.packages:
        await add_event(
            db,
            package_id=package.id,
            label=f"In Transit to {country_name}",
            location=current_location,
            actor_user_id=actor_user_id,
        )

    await log_audit(
        db, user_id=actor_user_id, action="CONSOLIDATION_IN_TRANSIT", entity_type="Consolidation",
        entity_id=str(consolidation.id), metadata={"shipmentCode": consolidation.shipment_code, "carrier": carrier},
    )
    await db.commit()
    for oid in sorted({p.order_id for p in consolidation.packages if p.order_id is not None}, key=str):
        await sync_order_status_from_packages(db, oid, actor_user_id=actor_user_id)
    await db.refresh(consolidation)
    return consolidation


async def record_transit_update(
    db: AsyncSession,
    *,
    consolidation_id: uuid.UUID,
    current_location: str | None,
    estimated_arrival: datetime | None,
    actor_user_id: uuid.UUID,
) -> Consolidation:
    consolidation = await db.get(Consolidation, consolidation_id, options=[selectinload(Consolidation.packages)])
    if consolidation is None:
        raise ConsolidationNotFoundError(f"Consolidation {consolidation_id} not found.")
    if consolidation.status != ConsolidationStatus.IN_TRANSIT:
        raise InvalidConsolidationTransitionError(f"Cannot record a transit update from status {consolidation.status.value}.")

    if current_location is not None:
        consolidation.current_location = current_location
    if estimated_arrival is not None:
        consolidation.estimated_arrival = estimated_arrival

    country_name = _destination_country_name(consolidation.destination_country_code)
    for package in consolidation.packages:
        await add_event(
            db,
            package_id=package.id,
            label=f"In Transit to {country_name}",
            location=current_location,
            actor_user_id=actor_user_id,
        )

    await log_audit(
        db, user_id=actor_user_id, action="CONSOLIDATION_TRANSIT_UPDATE", entity_type="Consolidation",
        entity_id=str(consolidation.id), metadata={"currentLocation": current_location},
    )
    await db.commit()
    await db.refresh(consolidation)
    return consolidation


async def mark_arrived_destination(db: AsyncSession, *, consolidation_id: uuid.UUID, actor_user_id: uuid.UUID) -> Consolidation:
    consolidation = await db.get(
        Consolidation,
        consolidation_id,
        populate_existing=True,
        options=[selectinload(Consolidation.packages)],
    )
    if consolidation is None:
        raise ConsolidationNotFoundError(f"Consolidation {consolidation_id} not found.")
    if consolidation.status != ConsolidationStatus.IN_TRANSIT:
        raise InvalidConsolidationTransitionError(f"Cannot mark arrived from status {consolidation.status.value}.")

    country_name = _destination_country_name(consolidation.destination_country_code)
    consolidation.status = ConsolidationStatus.ARRIVED
    consolidation.arrival_date = datetime.now(UTC)
    consolidation.current_location = country_name

    await db.refresh(consolidation, attribute_names=["packages"])
    arrived_packages = list(consolidation.packages)
    for package in arrived_packages:
        if consolidation.destination_warehouse_id is not None:
            package.warehouse_id = consolidation.destination_warehouse_id
        leg = await db.scalar(select(PackageConsolidationLeg).where(
            PackageConsolidationLeg.package_id == package.id,
            PackageConsolidationLeg.consolidation_id == consolidation.id,
        ))
        final_country = await _package_destination_country(db, package)
        handling_mode = leg.handling_mode if leg else "FINAL_IMPORT"
        if final_country != consolidation.destination_country_code and handling_mode == "TRANSIT":
            package.status = PackageStatus.AT_TRANSIT_HUB
            await add_event(
                db, package_id=package.id, label=f"Arrived at transit hub in {country_name}",
                location=country_name, actor_user_id=actor_user_id,
            )
        else:
            package.status = PackageStatus.AWAITING_CUSTOMS
            await add_event(
                db, package_id=package.id, label=f"Customs processing in {country_name}",
                location=country_name, actor_user_id=actor_user_id,
            )
            db.add(CustomsDeclaration(
                package_id=package.id,
                consolidation_id=consolidation.id,
                country_code=consolidation.destination_country_code,
                handling_mode=("FINAL_IMPORT" if final_country == consolidation.destination_country_code else handling_mode),
                notes=f"Consolidation {consolidation.consolidation_code}",
                status=CustomsStatus.PREPARING,
            ))

    await log_audit(
        db, user_id=actor_user_id, action="CONSOLIDATION_ARRIVED_DESTINATION", entity_type="Consolidation",
        entity_id=str(consolidation.id), metadata={"packageCount": len(consolidation.packages)},
    )
    await db.commit()
    for oid in sorted({p.order_id for p in consolidation.packages if p.order_id is not None}, key=str):
        await sync_order_status_from_packages(db, oid, actor_user_id=actor_user_id)
    await db.refresh(consolidation)
    return consolidation


async def mark_arrived_kenya(db: AsyncSession, *, consolidation_id: uuid.UUID, actor_user_id: uuid.UUID) -> Consolidation:
    """Backward-compatible service alias for pre-existing clients."""
    return await mark_arrived_destination(db, consolidation_id=consolidation_id, actor_user_id=actor_user_id)


async def report_exception(
    db: AsyncSession,
    *,
    consolidation_id: uuid.UUID,
    exception_type: OpsExceptionType,
    severity: OpsExceptionSeverity,
    description: str | None,
    actor_user_id: uuid.UUID,
) -> OpsException:
    """Logs an operational exception against a shipment/consolidation
    without necessarily changing its status - e.g. an arrival mismatch
    (fewer/more packages arrived than expected) still needs to be
    investigated, not silently auto-resolved (spec section 34)."""
    consolidation = await db.get(Consolidation, consolidation_id)
    if consolidation is None:
        raise ConsolidationNotFoundError(f"Consolidation {consolidation_id} not found.")

    exception = OpsException(
        type=exception_type,
        severity=severity,
        entity_type="Consolidation",
        entity_id=str(consolidation.id),
        description=description,
        status=OpsExceptionStatus.OPEN,
    )
    db.add(exception)

    await log_audit(
        db, user_id=actor_user_id, action="REPORT_CONSOLIDATION_EXCEPTION", entity_type="Consolidation",
        entity_id=str(consolidation.id), metadata={"exceptionType": exception_type.value, "severity": severity.value},
    )
    await db.commit()
    await db.refresh(exception)
    return exception
