import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_supplier, get_current_user, get_db, require_supplier
from app.models.catalog import Supplier
from app.models.guides import Guide
from app.models.identity import User
from app.routers.guide_media import upload_guide_asset
from app.schemas.guides import GuideOut, GuideWrite
from app.services.audit import log_audit
from app.services.guides import get_owned_guide, guide_out, list_guides, save_guide, submit_guide

router = APIRouter(prefix="/supplier/guides", tags=["supplier-guides"], dependencies=[Depends(require_supplier)])


@router.get("", response_model=list[GuideOut])
async def list_my_guides(db: AsyncSession = Depends(get_db), supplier: Supplier = Depends(get_current_supplier)):
    return [guide_out(guide) for guide in await list_guides(db, supplier_id=supplier.id)]


@router.post("", response_model=GuideOut, status_code=201)
async def create_my_guide(
    payload: GuideWrite,
    db: AsyncSession = Depends(get_db),
    supplier: Supplier = Depends(get_current_supplier),
    user: User = Depends(get_current_user),
):
    guide = Guide(slug=payload.slug, topic=payload.topic, supplier_id=supplier.id, author_id=user.id, status="DRAFT", content_json={})
    db.add(guide)
    await db.flush()
    await save_guide(db, guide, payload, user=user, action="guide_created")
    await db.commit()
    await db.refresh(guide)
    return guide_out(guide)


@router.put("/{guide_id}", response_model=GuideOut)
async def update_my_guide(
    guide_id: uuid.UUID,
    payload: GuideWrite,
    db: AsyncSession = Depends(get_db),
    supplier: Supplier = Depends(get_current_supplier),
    user: User = Depends(get_current_user),
):
    guide = await get_owned_guide(db, guide_id, supplier)
    if guide.status == "PENDING_REVIEW":
        raise HTTPException(status_code=409, detail="Wait for the current review before editing this guide.")
    await save_guide(db, guide, payload, user=user, action="guide_updated")
    guide.status = "DRAFT"
    await db.commit()
    await db.refresh(guide)
    return guide_out(guide)


@router.post("/{guide_id}/submit", response_model=GuideOut)
async def submit_my_guide(
    guide_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    supplier: Supplier = Depends(get_current_supplier),
    user: User = Depends(get_current_user),
):
    guide = await get_owned_guide(db, guide_id, supplier)
    if guide.status == "PENDING_REVIEW":
        raise HTTPException(status_code=409, detail="This guide is already awaiting review.")
    await submit_guide(db, guide, user)
    await db.commit()
    await db.refresh(guide)
    return guide_out(guide)


@router.post("/media")
async def upload_my_guide_media(
    file: UploadFile = File(...),
    media_type: str = Form(...),
    duration_seconds: int | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await upload_guide_asset(file=file, media_type=media_type, duration_seconds=duration_seconds)
    await log_audit(db, user_id=user.id, action="supplier_guide_media_uploaded", entity_type="guide_media", entity_id=result["public_id"], metadata={"media_type": result["media_type"]})
    await db.commit()
    return result
