import hashlib
import hmac

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.rate_limit import get_client_ip, rate_limit
from app.db.session import get_db
from app.schemas.privacy import (
    ExternalShipmentErasureStart,
    ExternalShipmentErasureStartOut,
    ExternalShipmentErasureVerify,
    ExternalShipmentErasureVerifyOut,
)
from app.services import privacy_requests as privacy_service

router = APIRouter(prefix="/privacy", tags=["privacy-requests"])

_START_MESSAGE = "If the parcel details match, a one-time code has been sent to the contact on file."
_VERIFY_MESSAGE = "If the code was valid, the privacy team can now review your request."


@router.post(
    "/external-shipment-erasure/start",
    response_model=ExternalShipmentErasureStartOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_external_shipment_erasure(
    payload: ExternalShipmentErasureStart,
    background_tasks: BackgroundTasks,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ExternalShipmentErasureStartOut:
    client_ip = get_client_ip(dict(request.headers), request.client.host if request.client else None)
    if not await rate_limit(f"privacy-erasure-start-ip:{client_ip}", 5, 3600):
        raise HTTPException(status_code=429, detail="Please try again later.")

    settings = get_settings()
    fingerprint = hmac.new(
        settings.jwt_secret.encode("utf-8"),
        f"{payload.tracking_number.strip().upper()}:{payload.contact.strip().casefold()}".encode(),
        hashlib.sha256,
    ).hexdigest()
    if not await rate_limit(f"privacy-erasure-start-contact:{fingerprint}", 3, 3600):
        raise HTTPException(status_code=429, detail="Please try again later.")

    verification_id, delivery = await privacy_service.start_external_shipment_erasure(
        db,
        tracking_number=payload.tracking_number,
        contact=payload.contact,
    )
    if delivery is not None:
        background_tasks.add_task(privacy_service.deliver_external_erasure_code, *delivery)
    return ExternalShipmentErasureStartOut(verification_id=verification_id, message=_START_MESSAGE)


@router.post(
    "/external-shipment-erasure/verify",
    response_model=ExternalShipmentErasureVerifyOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def verify_external_shipment_erasure(
    payload: ExternalShipmentErasureVerify,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ExternalShipmentErasureVerifyOut:
    client_ip = get_client_ip(dict(request.headers), request.client.host if request.client else None)
    if not await rate_limit(f"privacy-erasure-verify-ip:{client_ip}", 12, 600):
        raise HTTPException(status_code=429, detail="Please try again later.")
    await privacy_service.verify_external_shipment_erasure(
        db,
        challenge_id=payload.verification_id,
        code=payload.code,
    )
    return ExternalShipmentErasureVerifyOut(message=_VERIFY_MESSAGE)
