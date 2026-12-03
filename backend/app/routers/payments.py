import hmac
import uuid
from decimal import Decimal, InvalidOperation
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.deps import get_db, require_strict_admin
from app.core.rate_limit import get_client_ip, rate_limit
from app.models.enums import PaymentProviderType
from app.models.identity import User
from app.models.payments import Payment
from app.services import payments as payments_service

router = APIRouter(prefix="/payments", tags=["payments"])
settings = get_settings()


class BankTransferConfirmRequest(BaseModel):
    payment_id: uuid.UUID


@router.post("/bank-transfer/confirm")
async def confirm_bank_transfer(
    payload: BankTransferConfirmRequest,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_strict_admin),
) -> dict[str, bool]:
    try:
        await payments_service.confirm_bank_transfer_payment(db, payload.payment_id, admin.id)
    except payments_service.PaymentActionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True}


@router.post("/bank-transfer/reject")
async def reject_bank_transfer(
    payload: BankTransferConfirmRequest,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_strict_admin),
) -> dict[str, bool]:
    try:
        await payments_service.reject_bank_transfer_payment(db, payload.payment_id, admin.id)
    except payments_service.PaymentActionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True}


@router.post("/mpesa/callback")
async def mpesa_callback(request: Request, db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Safaricom Daraja STK push result webhook.
    Requires the configured shared token in production and verifies all success metadata."""
    ip = get_client_ip(dict(request.headers), request.client.host if request.client else None)
    if settings.mpesa_allowed_ips and ip not in settings.mpesa_allowed_ips:
        raise HTTPException(status_code=403, detail="Callback source IP not allowed")
    if settings.app_env == "production" and not settings.mpesa_webhook_secret:
        raise HTTPException(status_code=503, detail="M-Pesa callback verification is unavailable")
    if settings.mpesa_webhook_secret:
        token = request.query_params.get("token") or request.headers.get("x-mpesa-secret") or ""
        if not hmac.compare_digest(token, settings.mpesa_webhook_secret):
            raise HTTPException(status_code=403, detail="Invalid callback secret")

    if not await rate_limit(f"mpesa-callback:{ip}", limit=60, window_seconds=60):
        return {"ResultCode": 1, "ResultDesc": "Rate limited"}

    try:
        payload = await request.json()
        callback = payload["Body"]["stkCallback"]
        checkout_request_id = str(callback["CheckoutRequestID"])
        result_code = int(callback["ResultCode"])
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=400, detail="Malformed M-Pesa callback payload") from exc

    payment = await db.scalar(
        select(Payment).where(
            Payment.provider == PaymentProviderType.MPESA, Payment.provider_ref == checkout_request_id
        )
    )
    if payment is None:
        # Acknowledge anyway so Safaricom doesn't retry indefinitely on an unknown ref.
        return {"ResultCode": 0, "ResultDesc": "Accepted"}

    is_success = result_code == 0
    receipt_number = None
    paid_amount: Decimal | None = None
    for item in (callback.get("CallbackMetadata") or {}).get("Item", []):
        if not isinstance(item, dict):
            continue
        if item.get("Name") == "MpesaReceiptNumber":
            receipt_number = item.get("Value")
        elif item.get("Name") == "Amount" and item.get("Value") is not None:
            try:
                paid_amount = Decimal(str(item["Value"]))
            except (InvalidOperation, ValueError, TypeError):
                paid_amount = None

    if is_success:
        expected_amount = payment.provider_amount_kes
        is_success = (
            payment.currency_code == "KES"
            and paid_amount is not None
            and expected_amount is not None
            and paid_amount == Decimal(expected_amount)
            and receipt_number is not None
            and bool(str(receipt_number).strip())
        )

    await payments_service.apply_mpesa_callback(
        db,
        payment,
        is_success=is_success,
        result_desc=str(callback.get("ResultDesc", "")),
        raw_payload=payload,
        receipt_number=str(receipt_number) if receipt_number is not None else None,
    )

    return {"ResultCode": 0, "ResultDesc": "Accepted"}
