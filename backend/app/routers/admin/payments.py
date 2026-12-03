from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, require_admin
from app.models.enums import PaymentProviderType, PaymentStatus
from app.models.payments import Payment
from app.schemas.admin_payments import AdminPaymentListItemOut, AdminPaymentsOut
from app.services import payments as payments_service

router = APIRouter(prefix="/admin/payments", tags=["admin-payments"], dependencies=[Depends(require_admin)])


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
        provider_receipt_number=payment.provider_receipt_number,
        proof_of_payment_url=payment.proof_of_payment_url,
        confirmed_by_name=payment.confirmed_by.name if payment.confirmed_by else None,
        created_at=payment.created_at,
    )


@router.get("", response_model=AdminPaymentsOut)
async def list_admin_payments(db: AsyncSession = Depends(get_db)) -> AdminPaymentsOut:
    """Three independently-filtered views over the Payment table."""
    all_pending = await payments_service.list_payments(
        db, statuses=[PaymentStatus.INITIATED, PaymentStatus.PENDING], limit=100
    )
    pending_bank_transfers = [
        p for p in all_pending if p.provider in {PaymentProviderType.BANK_TRANSFER, PaymentProviderType.MOBILE_MONEY}
    ]
    mpesa_payments = await payments_service.list_payments(db, provider=PaymentProviderType.MPESA)
    all_resolved = await payments_service.list_payments(
        db, statuses=[PaymentStatus.SUCCESS, PaymentStatus.FAILED], limit=100
    )
    resolved_bank_transfers = [
        p for p in all_resolved if p.provider in {PaymentProviderType.BANK_TRANSFER, PaymentProviderType.MOBILE_MONEY}
    ]

    return AdminPaymentsOut(
        pending_bank_transfers=[_to_out(p) for p in pending_bank_transfers],
        mpesa_payments=[_to_out(p) for p in mpesa_payments],
        resolved_bank_transfers=[_to_out(p) for p in resolved_bank_transfers],
    )
