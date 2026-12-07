from datetime import UTC, date, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.identity import User
from app.models.legal_documents import LegalDocumentRevision
from app.models.pricing import CountryShippingRule
from app.schemas.legal_documents import LEGAL_LOCALES, LegalDocumentWrite, LegalTranslation
from app.services.audit import log_audit


async def get_active_markets(db: AsyncSession) -> list[CountryShippingRule]:
    result = await db.scalars(
        select(CountryShippingRule)
        .where(CountryShippingRule.is_active.is_(True))
        .where(CountryShippingRule.is_market_ready.is_(True))
        .order_by(CountryShippingRule.country_name)
    )
    return list(result.all())


async def list_revisions(db: AsyncSession) -> list[LegalDocumentRevision]:
    result = await db.scalars(
        select(LegalDocumentRevision).order_by(
            LegalDocumentRevision.document_type,
            LegalDocumentRevision.country_code,
            LegalDocumentRevision.version.desc(),
        )
    )
    return list(result.all())


async def save_draft(
    db: AsyncSession, payload: LegalDocumentWrite, actor: User
) -> LegalDocumentRevision:
    scope = payload.country_code
    if scope != "GLOBAL":
        market = await db.scalar(
            select(CountryShippingRule).where(
                CountryShippingRule.country_code == scope,
                CountryShippingRule.is_active.is_(True),
                CountryShippingRule.is_market_ready.is_(True),
            )
        )
        if market is None:
            raise HTTPException(status_code=404, detail="Active country market not found")

    draft = await db.scalar(
        select(LegalDocumentRevision)
        .where(
            LegalDocumentRevision.document_type == payload.document_type,
            LegalDocumentRevision.country_code == scope,
            LegalDocumentRevision.status == "DRAFT",
        )
        .order_by(LegalDocumentRevision.version.desc())
        .limit(1)
    )
    if draft is None:
        max_version = await db.scalar(
            select(func.max(LegalDocumentRevision.version)).where(
                LegalDocumentRevision.document_type == payload.document_type,
                LegalDocumentRevision.country_code == scope,
            )
        )
        draft = LegalDocumentRevision(
            document_type=payload.document_type,
            country_code=scope,
            version=(max_version or 0) + 1,
            status="DRAFT",
            translations={},
            source_references=[],
            created_by_id=actor.id,
        )
        db.add(draft)

    draft.translations = payload.translations
    draft.source_references = [source.model_dump(mode="json") for source in payload.source_references]
    draft.effective_date = payload.effective_date
    await db.flush()
    await log_audit(
        db,
        user_id=actor.id,
        action="legal_document_draft_saved",
        entity_type="legal_document_revision",
        entity_id=str(draft.id),
        metadata={
            "document_type": payload.document_type,
            "country_code": scope,
            "version": draft.version,
        },
    )
    await db.commit()
    await db.refresh(draft)
    return draft


def _validate_publishable(revision: LegalDocumentRevision) -> dict[str, LegalTranslation]:
    missing_locales = set(LEGAL_LOCALES) - set(revision.translations)
    if missing_locales:
        raise HTTPException(
            status_code=422,
            detail=f"Add all language versions before publishing: {', '.join(sorted(missing_locales))}",
        )
    if not revision.source_references:
        raise HTTPException(status_code=422, detail="Add at least one HTTPS legal source before publishing")
    if revision.effective_date and revision.effective_date > date.today():
        raise HTTPException(
            status_code=422,
            detail="Future-dated editions are not supported yet; publish on or after the effective date.",
        )

    translations: dict[str, LegalTranslation] = {}
    for locale in LEGAL_LOCALES:
        try:
            translation = LegalTranslation.model_validate(revision.translations[locale])
        except Exception as exc:
            raise HTTPException(
                status_code=422,
                detail=f"The {locale.upper()} edition needs a title, summary, and complete sections.",
            ) from exc
        if not any(section.paragraphs or section.bullets for section in translation.sections):
            raise HTTPException(status_code=422, detail=f"The {locale.upper()} edition has no legal text.")
        translations[locale] = translation
    return translations


async def publish_revision(
    db: AsyncSession, revision_id: UUID, actor: User, *, review_confirmed: bool
) -> LegalDocumentRevision:
    if not review_confirmed:
        raise HTTPException(
            status_code=422,
            detail="Confirm that the legal copy and its local sources were reviewed before publishing.",
        )
    revision = await db.get(LegalDocumentRevision, revision_id)
    if revision is None:
        raise HTTPException(status_code=404, detail="Legal document draft not found")
    if revision.status != "DRAFT":
        raise HTTPException(status_code=409, detail="Only a draft legal document can be published")

    _validate_publishable(revision)
    if revision.effective_date is None:
        revision.effective_date = date.today()
    previous = await db.scalars(
        select(LegalDocumentRevision).where(
            LegalDocumentRevision.document_type == revision.document_type,
            LegalDocumentRevision.country_code == revision.country_code,
            LegalDocumentRevision.status == "PUBLISHED",
        )
    )
    for old_revision in previous:
        old_revision.status = "SUPERSEDED"

    revision.status = "PUBLISHED"
    revision.published_at = datetime.now(UTC)
    revision.published_by_id = actor.id
    await log_audit(
        db,
        user_id=actor.id,
        action="legal_document_published",
        entity_type="legal_document_revision",
        entity_id=str(revision.id),
        metadata={
            "document_type": revision.document_type,
            "country_code": revision.country_code,
            "version": revision.version,
            "effective_date": revision.effective_date.isoformat(),
            "review_confirmed": review_confirmed,
        },
    )
    await db.commit()
    await db.refresh(revision)
    return revision


async def get_published_document(
    db: AsyncSession, *, document_type: str, country_code: str, locale: str
) -> tuple[LegalDocumentRevision, bool, str]:
    if locale not in LEGAL_LOCALES:
        raise HTTPException(status_code=422, detail="Unsupported legal document language")
    scope = country_code.strip().upper()
    if len(scope) != 2 or not scope.isalpha():
        raise HTTPException(status_code=422, detail="Use a valid two-letter country code")
    market = await db.scalar(
        select(CountryShippingRule).where(
            CountryShippingRule.country_code == scope,
            CountryShippingRule.is_active.is_(True),
            CountryShippingRule.is_market_ready.is_(True),
        )
    )
    if market is None:
        raise HTTPException(status_code=404, detail="Active country market not found")

    for candidate_scope in (scope, "GLOBAL"):
        revision = await db.scalar(
            select(LegalDocumentRevision)
            .where(
                LegalDocumentRevision.document_type == document_type,
                LegalDocumentRevision.country_code == candidate_scope,
                LegalDocumentRevision.status == "PUBLISHED",
            )
            .order_by(LegalDocumentRevision.version.desc())
            .limit(1)
        )
        if revision is not None:
            # Every edition is validated across all three locales at publication time.
            return revision, candidate_scope == "GLOBAL", market.country_name
    raise HTTPException(status_code=404, detail="No approved legal edition is available yet")
