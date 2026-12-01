import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_db
from app.core.permissions import effective_rep_country, require_permission
from app.models.enums import PaymentProviderType, PaymentStatus
from app.models.identity import User
from app.models.orders import Order
from app.models.payments import Payment
from app.schemas.admin_payments import AdminPaymentListItemOut
from app.services import payments as payments_service

router = APIRouter(prefix="/warehouse/payments", tags=["warehouse-payments"])


def _to_out(payment: Payment) -> AdminPaymentListItemOut:
    return AdminPaymentListItemOut(
        id=payment.id,
        order_number=payment.order.order_number,
        customer_email=payment.order.user.email,
        shipping_country=payment.order.shipping_country,
        provider=payment.provider,
        status=payment.status,
        amount_kes=payment.amount_kes,
        currency_code=payment.currency_code,
        amount_local=payment.amount_local,
        provider_ref=payment.provider_ref,
        proof_of_payment_url=payment.proof_of_payment_url,
        confirmed_by_name=payment.confirmed_by.name if payment.confirmed_by else None,
        created_at=payment.created_at,
    )


@router.get("", response_model=list[AdminPaymentListItemOut])
async def list_country_manual_payments(
    status: PaymentStatus | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_permission("payments.country_verify")),
) -> list[AdminPaymentListItemOut]:
    stmt = (
        select(Payment)
        .join(Order, Payment.order_id == Order.id)
        .where(Payment.provider.in_([PaymentProviderType.BANK_TRANSFER, PaymentProviderType.MOBILE_MONEY]))
        .options(selectinload(Payment.order).selectinload(Order.user), selectinload(Payment.confirmed_by))
    )
    rep_country = effective_rep_country(user)
    if rep_country:
        stmt = stmt.where(Order.shipping_country == rep_country)
    if status is not None:
        stmt = stmt.where(Payment.status == status)
    else:
        stmt = stmt.where(Payment.status.in_([PaymentStatus.INITIATED, PaymentStatus.PENDING]))

    payments = (await db.execute(stmt.order_by(Payment.created_at.desc()).limit(50))).scalars().all()
    return [_to_out(p) for p in payments]


@router.post("/{payment_id}/confirm")
async def confirm_country_payment(
    payment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_permission("payments.country_verify")),
) -> dict[str, bool]:
    payment = await db.get(Payment, payment_id, options=[selectinload(Payment.order)])
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    rep_country = effective_rep_country(user)
    if rep_country and payment.order.shipping_country != rep_country:
        raise HTTPException(status_code=403, detail="Access denied for this country corridor")
    try:
        await payments_service.confirm_bank_transfer_payment(db, payment_id, user.id)
    except payments_service.PaymentActionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True}


@router.post("/{payment_id}/reject")
async def reject_country_payment(
    payment_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_permission("payments.country_verify")),
) -> dict[str, bool]:
    payment = await db.get(Payment, payment_id, options=[selectinload(Payment.order)])
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    rep_country = effective_rep_country(user)
    if rep_country and payment.order.shipping_country != rep_country:
        raise HTTPException(status_code=403, detail="Access denied for this country corridor")
    try:
        await payments_service.reject_bank_transfer_payment(db, payment_id, user.id)
    except payments_service.PaymentActionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True}
