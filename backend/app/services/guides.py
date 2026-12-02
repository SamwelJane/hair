import uuid
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalog import Supplier
from app.models.guides import Guide
from app.models.identity import User
from app.schemas.guides import GuideWrite
from app.services.audit import log_audit


def locale_from_header(accept_language: str | None) -> str:
    locale = (accept_language or "en").split(",", 1)[0].split("-", 1)[0].lower()
    return locale if locale in {"en", "fr", "vi"} else "en"


def guide_out(guide: Guide) -> dict:
    return {
        "id": guide.id,
        "slug": guide.slug,
        "topic": guide.topic,
        "status": guide.status,
        "translations": guide.content_json,
        "published_translations": guide.published_content_json,
        "rejection_note": guide.rejection_note,
        "submitted_at": guide.submitted_at,
        "published_at": guide.published_at,
    }


def public_guide_out(guide: Guide, locale: str) -> dict:
    translations = guide.published_content_json or {}
    content = translations.get(locale) or translations.get("en")
    return {"id": guide.id, "slug": guide.slug, "topic": guide.topic, "translations": content}


def validate_publish_content(payload: dict) -> None:
    required_locales = {"en", "fr", "vi"}
    if not required_locales.issubset(payload):
        raise HTTPException(status_code=422, detail="Complete English, French, and Vietnamese before publication.")
    for locale in required_locales:
        content = payload.get(locale) or {}
        image = content.get("hero_image") or {}
        if not content.get("title") or not content.get("summary") or not content.get("sections"):
            raise HTTPException(status_code=422, detail=f"Complete the guide content in {locale} before publication.")
        if content.get("rights_confirmed") is not True:
            raise HTTPException(status_code=422, detail=f"Confirm publication rights for all media in {locale}.")
        if not image.get("url") or not image.get("alt_text") or not image.get("source_url") or not image.get("license"):
            raise HTTPException(status_code=422, detail=f"Add a real, rights-documented hero photo in {locale} before publication.")
        if any(not section.get("title") or not section.get("body") for section in content.get("sections", [])):
            raise HTTPException(status_code=422, detail=f"Complete every section in {locale} before publication.")
        for section in content.get("sections", []):
            for image in section.get("media", []):
                if not image.get("url") or not image.get("alt_text") or not image.get("source_url") or not image.get("license"):
                    raise HTTPException(status_code=422, detail=f"Document photo source and usage rights in {locale}.")
        for video in content.get("videos", []):
            duration = video.get("duration_seconds")
            if not video.get("url") or not video.get("alt_text") or not video.get("source_url") or not video.get("license"):
                raise HTTPException(status_code=422, detail=f"Document video source and usage rights in {locale}.")
            if not isinstance(duration, (int, float)) or duration < 1 or duration > 90:
                raise HTTPException(status_code=422, detail="Guide demonstrations must be 90 seconds or shorter.")


async def get_owned_guide(db: AsyncSession, guide_id: uuid.UUID, supplier: Supplier) -> Guide:
    guide = await db.get(Guide, guide_id)
    if guide is None or guide.supplier_id != supplier.id:
        raise HTTPException(status_code=404, detail="Guide not found")
    return guide


async def get_guide_or_404(db: AsyncSession, guide_id: uuid.UUID) -> Guide:
    guide = await db.get(Guide, guide_id)
    if guide is None:
        raise HTTPException(status_code=404, detail="Guide not found")
    return guide


async def list_guides(db: AsyncSession, *, supplier_id: uuid.UUID | None = None, status: str | None = None) -> list[Guide]:
    query = select(Guide).order_by(Guide.updated_at.desc())
    if supplier_id is not None:
        query = query.where(Guide.supplier_id == supplier_id)
    if status:
        query = query.where(Guide.status == status.upper())
    return list((await db.scalars(query)).all())


async def save_guide(
    db: AsyncSession,
    guide: Guide,
    payload: GuideWrite,
    *,
    user: User,
    action: str,
) -> Guide:
    existing = await db.scalar(select(Guide).where(Guide.slug == payload.slug, Guide.id != guide.id))
    if existing:
        raise HTTPException(status_code=409, detail="That guide URL is already in use.")
    guide.slug = payload.slug
    guide.topic = payload.topic
    guide.content_json = payload.translations
    guide.rejection_note = None
    await log_audit(db, user_id=user.id, action=action, entity_type="guide", entity_id=str(guide.id))
    await db.flush()
    return guide


async def submit_guide(db: AsyncSession, guide: Guide, user: User) -> None:
    validate_publish_content(guide.content_json)
    guide.status = "PENDING_REVIEW"
    guide.submitted_at = datetime.now(timezone.utc)
    guide.rejection_note = None
    await log_audit(db, user_id=user.id, action="guide_submitted", entity_type="guide", entity_id=str(guide.id))

