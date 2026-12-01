import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_supplier, get_db, require_supplier
from app.models.catalog import Supplier
from app.models.enums import PromotionStatus, SupplierOrderStatus
from app.models.identity import User
from app.models.orders import Order, OrderItem
from app.models.payments import SupplierOrder
from app.models.promotions import SupplierPromotionRequest
from app.schemas.supplier_orders import (
    SupplierDashboardOut,
    SupplierOrderItemOut,
    SupplierOrderOut,
    UpdateSupplierOrderStatusRequest,
)
from app.services import suppliers as suppliers_service
from app.services.packages import get_primary_vn_warehouse, mask_customer_name

router = APIRouter(prefix="/supplier", tags=["supplier"], dependencies=[Depends(require_supplier)])

DEFAULT_VN_DROPOFF_ADDRESS = "Cherubim Express VN Hub — 128 Nguyen Trai, Thanh Xuan, Hanoi"


def _supplier_order_select():
    return select(SupplierOrder).options(
        selectinload(SupplierOrder.order).selectinload(Order.user),
        selectinload(SupplierOrder.order).selectinload(Order.items).selectinload(OrderItem.product),
        selectinload(SupplierOrder.order).selectinload(Order.items).selectinload(OrderItem.variant),
    )


def _to_out(supplier_order: SupplierOrder, *, dropoff_address: str = DEFAULT_VN_DROPOFF_ADDRESS) -> SupplierOrderOut:
    order = supplier_order.order
    # Only surface this supplier's own items, with full manufacturing specs and masked buyer identity.
    items = []
    for item in order.items:
        if item.product.supplier_id != supplier_order.supplier_id:
            continue
        p = item.product
        v = item.variant
        payout = item.supplier_unit_cost_usd or (
            Decimal(p.base_price_usd) + (Decimal(v.price_delta_usd) if v else Decimal(0))
        )
        items.append(
            SupplierOrderItemOut(
                product_name=p.name,
                variant_sku=v.sku if v else None,
                quantity=item.quantity,
                length=v.length if v else p.hair_length,
                density=v.density if v else None,
                texture=(v.texture if v and v.texture else None) or p.texture_pattern or p.texture,
                color=(v.color if v and v.color else None) or p.color,
                drawn_type=p.drawn_type.value if p.drawn_type else None,
                wig_construction=p.wig_construction.value if p.wig_construction else None,
                lace_type=p.lace_type.value if p.lace_type else None,
                lace_size=p.lace_size.value if p.lace_size else None,
                cap_size=p.cap_size.value if p.cap_size else p.wig_cap_size,
                wig_features=list(p.wig_features or []),
                unit_payout_usd=payout,
            )
        )
    return SupplierOrderOut(
        id=supplier_order.id,
        order_id=order.id,
        order_number=order.order_number,
        sub_order_number=supplier_order.sub_order_number,
        tracking_number=order.tracking_number,
        warehouse_dropoff_address=dropoff_address,
        customer_name=mask_customer_name(order.user.name),
        status=supplier_order.status,
        sent_at=supplier_order.sent_at,
        eta_days=supplier_order.eta_days,
        decline_reason=supplier_order.decline_reason,
        items=items,
    )


async def _resolve_vn_dropoff(db: AsyncSession) -> tuple[str, str]:
    try:
        wh = await get_primary_vn_warehouse(db)
        addr = f"{wh.city}, {wh.country}" if wh.city and not wh.address else (wh.address or DEFAULT_VN_DROPOFF_ADDRESS)
        return wh.name, addr
    except RuntimeError:
        return "Cherubim Express VN Hub", DEFAULT_VN_DROPOFF_ADDRESS


@router.get("/dashboard", response_model=SupplierDashboardOut)
async def get_supplier_dashboard(
    db: AsyncSession = Depends(get_db),
    supplier: Supplier = Depends(get_current_supplier),
) -> SupplierDashboardOut:
    orders = (
        await db.execute(
            _supplier_order_select().where(SupplierOrder.supplier_id == supplier.id)
        )
    ).scalars().all()
    perf = await suppliers_service.get_supplier_performance(db, supplier.id)
    active_promos = (
        await db.scalar(
            select(func.count())
            .select_from(SupplierPromotionRequest)
            .where(
                SupplierPromotionRequest.supplier_id == supplier.id,
                SupplierPromotionRequest.status.in_([PromotionStatus.APPROVED, PromotionStatus.ACTIVE]),
            )
        )
        or 0
    )
    total_payout = Decimal(0)
    for so in orders:
        if so.status == SupplierOrderStatus.DECLINED:
            continue
        for item in so.order.items:
            if item.product.supplier_id == supplier.id:
                unit_cost = item.supplier_unit_cost_usd or (
                    Decimal(item.product.base_price_usd) + (Decimal(item.variant.price_delta_usd) if item.variant else Decimal(0))
                )
                total_payout += unit_cost * item.quantity

    wh_name, wh_addr = await _resolve_vn_dropoff(db)
    return SupplierDashboardOut(
        pending_orders=sum(1 for o in orders if o.status == SupplierOrderStatus.SENT),
        in_production_orders=sum(
            1 for o in orders if o.status in (SupplierOrderStatus.ACKNOWLEDGED, SupplierOrderStatus.IN_PRODUCTION)
        ),
        ready_orders=sum(1 for o in orders if o.status == SupplierOrderStatus.READY),
        declined_orders=sum(1 for o in orders if o.status == SupplierOrderStatus.DECLINED),
        total_payout_usd=total_payout.quantize(Decimal("0.01")),
        on_time_rate_pct=perf.on_time_rate_pct,
        avg_processing_days=perf.avg_processing_days,
        active_promotions=active_promos,
        warehouse_dropoff_name=wh_name,
        warehouse_dropoff_address=wh_addr,
    )


@router.get("/orders", response_model=list[SupplierOrderOut])
async def list_my_orders(
    db: AsyncSession = Depends(get_db),
    supplier: Supplier = Depends(get_current_supplier),
) -> list[SupplierOrderOut]:
    _, dropoff_addr = await _resolve_vn_dropoff(db)
    supplier_orders = (
        (
            await db.execute(
                _supplier_order_select()
                .where(SupplierOrder.supplier_id == supplier.id)
                .order_by(SupplierOrder.sent_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return [_to_out(so, dropoff_address=dropoff_addr) for so in supplier_orders]


@router.post("/orders/{supplier_order_id}/status", response_model=SupplierOrderOut)
async def update_my_order_status(
    supplier_order_id: uuid.UUID,
    payload: UpdateSupplierOrderStatusRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_supplier),
    supplier: Supplier = Depends(get_current_supplier),
) -> SupplierOrderOut:
    try:
        await suppliers_service.update_supplier_order_status(
            db,
            supplier_order_id,
            supplier_id=supplier.id,
            to_status=payload.to_status,
            eta_days=payload.eta_days,
            decline_reason=payload.decline_reason,
            actor_user_id=user.id,
        )
    except suppliers_service.SupplierOrderNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except suppliers_service.ForbiddenSupplierOrderError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except suppliers_service.InvalidTransitionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _, dropoff_addr = await _resolve_vn_dropoff(db)
    refreshed = (
        await db.execute(_supplier_order_select().where(SupplierOrder.id == supplier_order_id))
    ).scalar_one()
    return _to_out(refreshed, dropoff_address=dropoff_addr)
