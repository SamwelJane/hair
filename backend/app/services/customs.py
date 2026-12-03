import uuid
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
from app.models.orders import Order
from app.models.package_legs import PackageConsolidationLeg
from app.models.packages import Package
from app.services.audit import log_audit
from app.services.country_catalog import COUNTRY_DEFAULTS_MAP
from app.services.notifications.whatsapp import (
    customer_customs_cleared_whatsapp_message,
    send_whatsapp,
)
from app.services.tracking_events import add_event


class CustomsDeclarationNotFoundError(Exception):
    pass


class InvalidCustomsTransitionError(Exception):
    pass


async def declare(
    db: AsyncSession,
    *,
    declaration_id: uuid.UUID,
    hs_code: str,
    declared_value_usd: Decimal,
    duty_usd: Decimal,
    vat_usd: Decimal,
    actor_user_id: uuid.UUID,
) -> CustomsDeclaration:
    declaration = await db.get(CustomsDeclaration, declaration_id)
    if declaration is None:
        raise CustomsDeclarationNotFoundError(f"Customs declaration {declaration_id} not found.")
    if declaration.status != CustomsStatus.PREPARING:
        raise InvalidCustomsTransitionError(f"Cannot declare from status {declaration.status.value}.")

    declaration.hs_code = hs_code
    declaration.declared_value_usd = declared_value_usd
    declaration.duty_usd = duty_usd
    declaration.vat_usd = vat_usd
    declaration.status = CustomsStatus.DECLARED

    await log_audit(
        db,
        user_id=actor_user_id,
        action="CUSTOMS_DECLARED",
        entity_type="CustomsDeclaration",
        entity_id=str(declaration.id),
        metadata={"hsCode": hs_code, "declaredValueUsd": str(declared_value_usd)},
    )
    await db.commit()
    await db.refresh(declaration)
    return declaration


async def raise_query(db: AsyncSession, *, declaration_id: uuid.UUID, note: str, actor_user_id: uuid.UUID) -> CustomsDeclaration:
    declaration = await db.get(CustomsDeclaration, declaration_id)
    if declaration is None:
        raise CustomsDeclarationNotFoundError(f"Customs declaration {declaration_id} not found.")
    if declaration.status != CustomsStatus.DECLARED:
        raise InvalidCustomsTransitionError(f"Cannot raise a query from status {declaration.status.value}.")

    declaration.status = CustomsStatus.QUERY_RAISED
    declaration.notes = note

    db.add(
        OpsException(
            type=OpsExceptionType.CUSTOMS_QUERY,
            severity=OpsExceptionSeverity.HIGH,
            entity_type="CustomsDeclaration",
            entity_id=str(declaration.id),
            description=note,
            status=OpsExceptionStatus.OPEN,
        )
    )
    await log_audit(
        db,
        user_id=actor_user_id,
        action="CUSTOMS_QUERY_RAISED",
        entity_type="CustomsDeclaration",
        entity_id=str(declaration.id),
        metadata={"note": note},
    )
    await db.commit()
    await db.refresh(declaration)
    return declaration


async def _notify_customs_cleared(db: AsyncSession, packages: list[Package]) -> None:
    """One WhatsApp message per unique order/external shipment, even when a
    consolidation contains several packages for the same owner."""
    notified_order_ids: set[uuid.UUID] = set()
    notified_shipment_ids: set[uuid.UUID] = set()
    for package in packages:
        if package.order_id is not None and package.order_id not in notified_order_ids:
            notified_order_ids.add(package.order_id)
            order = await db.get(Order, package.order_id, options=[selectinload(Order.user)])
            if order is not None:
                phone = (order.shipping_address or {}).get("phone") if isinstance(order.shipping_address, dict) else None
                if not phone and order.user:
                    phone = order.user.phone
                if phone:
                    lang = order.user.preferred_locale if order.user else "en"
                    cfg = COUNTRY_DEFAULTS_MAP.get((order.shipping_country or "KE").upper())
                    country_name = str(cfg["country_name"]) if cfg else order.shipping_country
                    hub_name = str(cfg["local_hub_name"]) if cfg else "our local office"
                    await send_whatsapp(
                        phone,
                        customer_customs_cleared_whatsapp_message(
                            order_number=order.order_number,
                            tracking_number=order.tracking_number,
                            country_name=country_name,
                            hub_name=hub_name,
                            lang=lang,
                        ),
                    )
        elif package.external_shipment_id is not None and package.external_shipment_id not in notified_shipment_ids:
            notified_shipment_ids.add(package.external_shipment_id)
            shipment = await db.get(ExternalShipment, package.external_shipment_id)
            if shipment is not None and shipment.customer_phone and not shipment.privacy_restricted:
                ext_cc = (shipment.destination_country_code or "KE").upper()
                ext_cfg = COUNTRY_DEFAULTS_MAP.get(ext_cc)
                await send_whatsapp(
                    shipment.customer_phone,
                    customer_customs_cleared_whatsapp_message(
                        order_number=shipment.tracking_number,
                        tracking_number=shipment.tracking_number,
                        country_name=str(ext_cfg["country_name"]) if ext_cfg else ext_cc,
                        hub_name=str(ext_cfg["local_hub_name"]) if ext_cfg else "our local office",
                        lang=str(ext_cfg["default_locale"]) if ext_cfg else "en",
                    ),
                )


async def clear(db: AsyncSession, *, declaration_id: uuid.UUID, actor_user_id: uuid.UUID) -> CustomsDeclaration:
    """Advance cleared packages to delivery or onward consolidation based
    on whether this declaration is at the parcel's final destination."""
    declaration = await db.get(CustomsDeclaration, declaration_id)
    if declaration is None:
        raise CustomsDeclarationNotFoundError(f"Customs declaration {declaration_id} not found.")
    if declaration.status not in (CustomsStatus.DECLARED, CustomsStatus.QUERY_RAISED):
        raise InvalidCustomsTransitionError(f"Cannot clear from status {declaration.status.value}.")

    declaration.status = CustomsStatus.CLEARED
    advanced_packages: list[Package] = []

    if declaration.package_id is not None:
        single_package = await db.get(Package, declaration.package_id)
        if single_package is not None:
            final_country = "KE"
            if single_package.order_id is not None:
                order = await db.get(Order, single_package.order_id)
                final_country = (order.shipping_country if order and order.shipping_country else "KE").upper()
            elif single_package.external_shipment_id is not None:
                shipment = await db.get(ExternalShipment, single_package.external_shipment_id)
                final_country = (shipment.destination_country_code if shipment else "KE").upper()
            is_final_import = declaration.country_code is None or final_country == declaration.country_code.upper()
            single_package.status = PackageStatus.READY_FOR_DELIVERY if is_final_import else PackageStatus.READY_FOR_CONSOLIDATION
            label = "Ready for Delivery" if is_final_import else f"Cleared for onward shipment from {declaration.country_code}"
            await add_event(db, package_id=single_package.id, label=label, location=declaration.country_code, actor_user_id=actor_user_id)
            advanced_packages.append(single_package)
        if declaration.consolidation_id is not None:
            leg_packages = (await db.execute(
                select(Package).join(PackageConsolidationLeg, PackageConsolidationLeg.package_id == Package.id)
                .where(PackageConsolidationLeg.consolidation_id == declaration.consolidation_id)
            )).scalars().all()
            if all(package.status != PackageStatus.AWAITING_CUSTOMS for package in leg_packages):
                arrived_leg = await db.get(Consolidation, declaration.consolidation_id)
                if arrived_leg is not None:
                    arrived_leg.status = ConsolidationStatus.CLOSED
    elif declaration.consolidation_id is not None:
        consolidation = await db.get(
            Consolidation, declaration.consolidation_id, options=[selectinload(Consolidation.packages)]
        )
        if consolidation is not None:
            consolidation.status = ConsolidationStatus.CLOSED
            for package in consolidation.packages:
                package.status = PackageStatus.READY_FOR_DELIVERY
                await add_event(db, package_id=package.id, label="Ready for Delivery", actor_user_id=actor_user_id)
                advanced_packages.append(package)

    await log_audit(
        db, user_id=actor_user_id, action="CUSTOMS_CLEARED", entity_type="CustomsDeclaration",
        entity_id=str(declaration.id), metadata={},
    )
    await db.commit()
    await db.refresh(declaration)

    await _notify_customs_cleared(
        db, [package for package in advanced_packages if package.status == PackageStatus.READY_FOR_DELIVERY]
    )

    return declaration
