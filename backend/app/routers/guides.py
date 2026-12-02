from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.guides import Guide
from app.services.guides import locale_from_header, public_guide_out

router = APIRouter(prefix="/guides", tags=["guides"])


@router.get("")
async def list_published_guides(
    db: AsyncSession = Depends(get_db),
    accept_language: str | None = Header(default=None, alias="Accept-Language"),
) -> list[dict]:
    locale = locale_from_header(accept_language)
    guides = await db.scalars(
        select(Guide)
        .where(Guide.status.in_(["PUBLISHED", "DRAFT", "PENDING_REVIEW"]), Guide.published_content_json.is_not(None))
        .order_by(Guide.topic, Guide.slug)
    )
    return [public_guide_out(guide, locale) for guide in guides]


@router.get("/{slug}")
async def get_published_guide(
    slug: str,
    db: AsyncSession = Depends(get_db),
    accept_language: str | None = Header(default=None, alias="Accept-Language"),
) -> dict:
    guide = await db.scalar(
        select(Guide).where(
            Guide.slug == slug,
            Guide.status.in_(["PUBLISHED", "DRAFT", "PENDING_REVIEW"]),
            Guide.published_content_json.is_not(None),
        )
    )
    if guide is None:
        raise HTTPException(status_code=404, detail="Guide not found")
    return public_guide_out(guide, locale_from_header(accept_language))
