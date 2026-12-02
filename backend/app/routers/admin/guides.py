import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db, require_admin
from app.models.guides import Guide
from app.models.identity import User
from app.routers.guide_media import upload_guide_asset
from app.schemas.guides import GuideOut, GuideWrite, RejectGuideIn
from app.services.audit import log_audit
from app.services.guides import (
    get_guide_or_404,
    guide_out,
    list_guides,
    save_guide,
    validate_publish_content,
)

router = APIRouter(prefix="/admin/guides", tags=["admin-guides"], dependencies=[Depends(require_admin)])


@router.get("", response_model=list[GuideOut])
async def list_all_guides(status: str | None = None, db: AsyncSession = Depends(get_db)):
    return [guide_out(guide) for guide in await list_guides(db, status=status)]


@router.post("", response_model=GuideOut, status_code=201)
async def create_admin_guide(
    payload: GuideWrite,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    guide = Guide(slug=payload.slug, topic=payload.topic, supplier_id=None, author_id=user.id, status="DRAFT", content_json={})
    db.add(guide)
    await db.flush()
    await save_guide(db, guide, payload, user=user, action="admin_guide_created")
    await db.commit()
    await db.refresh(guide)
    return guide_out(guide)


@router.put("/{guide_id}", response_model=GuideOut)
async def update_admin_guide(
    guide_id: uuid.UUID,
    payload: GuideWrite,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    guide = await get_guide_or_404(db, guide_id)
    await save_guide(db, guide, payload, user=user, action="admin_guide_updated")
    if guide.status not in {"PENDING_REVIEW", "PUBLISHED"}:
        guide.status = "DRAFT"
    await db.commit()
    await db.refresh(guide)
    return guide_out(guide)


@router.post("/{guide_id}/publish", response_model=GuideOut)
async def publish_admin_guide(
    guide_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    guide = await get_guide_or_404(db, guide_id)
    validate_publish_content(guide.content_json)
    guide.published_content_json = guide.content_json
    guide.status = "PUBLISHED"
    guide.published_at = datetime.now(timezone.utc)
    guide.rejection_note = None
    await log_audit(db, user_id=user.id, action="admin_guide_published", entity_type="guide", entity_id=str(guide.id))
    await db.commit()
    await db.refresh(guide)
    return guide_out(guide)


@router.post("/{guide_id}/approve", response_model=GuideOut)
async def approve_supplier_guide(
    guide_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    guide = await get_guide_or_404(db, guide_id)
    if guide.status != "PENDING_REVIEW":
        raise HTTPException(status_code=409, detail="Only guides awaiting review can be approved.")
    validate_publish_content(guide.content_json)
    guide.published_content_json = guide.content_json
    guide.status = "PUBLISHED"
    guide.published_at = datetime.now(timezone.utc)
    guide.rejection_note = None
    await log_audit(db, user_id=user.id, action="supplier_guide_approved", entity_type="guide", entity_id=str(guide.id))
    await db.commit()
    await db.refresh(guide)
    return guide_out(guide)


@router.post("/{guide_id}/reject", response_model=GuideOut)
async def reject_supplier_guide(
    guide_id: uuid.UUID,
    payload: RejectGuideIn,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    guide = await get_guide_or_404(db, guide_id)
    if guide.status != "PENDING_REVIEW":
        raise HTTPException(status_code=409, detail="Only guides awaiting review can be rejected.")
    guide.status = "PUBLISHED" if guide.published_content_json else "REJECTED"
    guide.rejection_note = payload.feedback
    await log_audit(db, user_id=user.id, action="supplier_guide_rejected", entity_type="guide", entity_id=str(guide.id), metadata={"feedback": payload.feedback})
    await db.commit()
    await db.refresh(guide)
    return guide_out(guide)


@router.post("/{guide_id}/archive", response_model=GuideOut)
async def archive_guide(
    guide_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    guide = await get_guide_or_404(db, guide_id)
    guide.status = "ARCHIVED"
    guide.published_content_json = None
    await log_audit(db, user_id=user.id, action="guide_archived", entity_type="guide", entity_id=str(guide.id))
    await db.commit()
    await db.refresh(guide)
    return guide_out(guide)


@router.post("/media")
async def upload_admin_guide_media(
    file: UploadFile = File(...),
    media_type: str = Form(...),
    duration_seconds: int | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await upload_guide_asset(file=file, media_type=media_type, duration_seconds=duration_seconds)
    await log_audit(db, user_id=user.id, action="admin_guide_media_uploaded", entity_type="guide_media", entity_id=result["public_id"], metadata={"media_type": result["media_type"]})
    await db.commit()
    return result
