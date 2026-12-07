import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db, require_admin
from app.models.identity import User
from app.schemas.legal_documents import (
    LegalDocumentOut,
    LegalDocumentWrite,
    LegalMarketOut,
    LegalPublishConfirmation,
)
from app.services import legal_documents as legal_service

router = APIRouter(
    prefix="/admin/legal-documents",
    tags=["admin-legal-documents"],
    dependencies=[Depends(require_admin)],
)


@router.get("", response_model=list[LegalDocumentOut])
async def list_legal_document_revisions(db: AsyncSession = Depends(get_db)):
    return await legal_service.list_revisions(db)


@router.get("/markets", response_model=list[LegalMarketOut])
async def list_legal_markets(db: AsyncSession = Depends(get_db)):
    markets = await legal_service.get_active_markets(db)
    return [LegalMarketOut(country_code="GLOBAL", country_name="Global interim edition")] + [
        LegalMarketOut(country_code=market.country_code, country_name=market.country_name)
        for market in markets
    ]


@router.put("", response_model=LegalDocumentOut)
async def save_legal_document_draft(
    payload: LegalDocumentWrite,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return await legal_service.save_draft(db, payload, user)


@router.post("/{revision_id}/publish", response_model=LegalDocumentOut)
async def publish_legal_document(
    revision_id: uuid.UUID,
    payload: LegalPublishConfirmation,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return await legal_service.publish_revision(
        db, revision_id, user, review_confirmed=payload.review_confirmed
    )
