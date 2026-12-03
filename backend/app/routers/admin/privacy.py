import uuid
from typing import Literal, cast

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, require_strict_admin
from app.models.identity import DataSubjectRequest, User
from app.schemas.privacy import (
    CompleteProcessorCleanup,
    DataSubjectRequestOut,
    ResolveDataSubjectRequest,
)
from app.services import privacy_requests as privacy_service

router = APIRouter(
    prefix="/admin/privacy/requests",
    tags=["admin-privacy"],
    dependencies=[Depends(require_strict_admin)],
)


def _to_out(request: DataSubjectRequest) -> DataSubjectRequestOut:
    return DataSubjectRequestOut(
        id=request.id,
        subject_type="account" if request.user_id is not None else "external_shipment",
        user_id=request.user_id,
        user_email=request.user.email if request.user is not None else None,
        user_name=request.user.name if request.user is not None else None,
        external_shipment_tracking_number=(
            request.external_shipment.tracking_number if request.external_shipment is not None else None
        ),
        status=cast(Literal["PENDING", "RETAINED", "FULFILLED"], request.status),
        requested_at=request.requested_at,
        verified_at=request.verified_at,
        reviewed_at=request.reviewed_at,
        resolution_note=request.resolution_note,
        review_again_at=request.review_again_at,
        media_cleanup_pending=request.media_cleanup_pending,
        processor_cleanup_pending=request.processor_cleanup_pending,
    )


@router.get("", response_model=list[DataSubjectRequestOut])
async def list_requests(
    status_filter: str | None = Query(default=None, alias="status"),
    db: AsyncSession = Depends(get_db),
) -> list[DataSubjectRequestOut]:
    if status_filter is not None and status_filter not in {"PENDING", "RETAINED", "FULFILLED"}:
        raise HTTPException(status_code=422, detail="Invalid privacy request status.")
    requests = await privacy_service.list_erasure_requests(db)
    if status_filter:
        requests = [item for item in requests if item.status == status_filter]
    return [_to_out(item) for item in requests]


@router.post("/{request_id}/resolve", response_model=DataSubjectRequestOut)
async def resolve_request(
    request_id: uuid.UUID,
    payload: ResolveDataSubjectRequest,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_strict_admin),
) -> DataSubjectRequestOut:
    try:
        request = await privacy_service.resolve_erasure_request(
            db,
            request_id=request_id,
            decision=payload.decision,
            resolution_note=payload.resolution_note,
            actor_user_id=admin.id,
            review_again_at=payload.review_again_at,
        )
    except privacy_service.PrivacyRequestError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 409
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    await db.refresh(request, attribute_names=["user", "external_shipment"])
    return _to_out(request)


@router.post("/{request_id}/processor-cleanup", response_model=DataSubjectRequestOut)
async def confirm_processor_cleanup(
    request_id: uuid.UUID,
    payload: CompleteProcessorCleanup,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_strict_admin),
) -> DataSubjectRequestOut:
    try:
        request = await privacy_service.complete_processor_cleanup(
            db,
            request_id=request_id,
            actor_user_id=admin.id,
            note=payload.note,
        )
    except privacy_service.PrivacyRequestError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 409
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    await db.refresh(request, attribute_names=["user", "external_shipment"])
    return _to_out(request)


@router.post("/{request_id}/media-cleanup", response_model=DataSubjectRequestOut)
async def retry_media_cleanup(
    request_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_strict_admin),
) -> DataSubjectRequestOut:
    try:
        request = await privacy_service.retry_media_cleanup(
            db,
            request_id=request_id,
            actor_user_id=admin.id,
        )
    except privacy_service.PrivacyRequestError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 409
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    await db.refresh(request, attribute_names=["user", "external_shipment"])
    return _to_out(request)
