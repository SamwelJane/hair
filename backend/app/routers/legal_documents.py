from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db
from app.schemas.legal_documents import LegalDocumentPublicOut, LegalDocumentType, LegalLocale
from app.services import legal_documents as legal_service

router = APIRouter(prefix="/legal", tags=["legal-documents"])


@router.get("/{document_type}", response_model=LegalDocumentPublicOut)
async def get_legal_document(
    document_type: LegalDocumentType,
    country_code: str = Query(min_length=2, max_length=2),
    locale: LegalLocale = "en",
    db: AsyncSession = Depends(get_db),
) -> LegalDocumentPublicOut:
    revision, is_fallback, country_name = await legal_service.get_published_document(
        db, document_type=document_type, country_code=country_code, locale=locale
    )
    translation = revision.translations[locale]
    return LegalDocumentPublicOut(
        document_type=document_type,
        requested_country_code=country_code.upper(),
        country_code=revision.country_code,
        country_name=country_name,
        is_global_fallback=is_fallback,
        locale=locale,
        version=revision.version,
        effective_date=revision.effective_date,
        published_at=revision.published_at,
        translation=translation,
        source_references=revision.source_references,
    )
