"""Seed first-pass legal document drafts without publishing them.

Run after `alembic upgrade head` from the backend folder:
    python -m app.scripts.seed_legal_draft_templates
"""

import asyncio

from sqlalchemy import select

from app.db.session import async_session_factory
from app.models.enums import UserRole
from app.models.identity import AuditLog, User
from app.models.legal_documents import LegalDocumentRevision
from app.services.audit import log_audit
from app.services.legal_documents import get_active_markets
from app.services.legal_draft_templates import draft_source_references, draft_translations


async def seed() -> int:
    created = 0
    refreshed = 0
    async with async_session_factory() as db:
        admin = await db.scalar(
            select(User).where(User.role == UserRole.ADMIN).order_by(User.created_at).limit(1)
        )
        markets = await get_active_markets(db)
        if admin is None:
            raise RuntimeError("Create an admin account before seeding legal drafts.")
        scopes = [("GLOBAL", None, None), *(
            (
                market.country_code,
                market.country_name,
                {
                    "currency_code": market.currency_code,
                    "currency_symbol": market.currency_symbol,
                    "local_hub_name": market.local_hub_name,
                    "estimated_days_min": market.estimated_days_min,
                    "estimated_days_max": market.estimated_days_max,
                    "payment_methods": market.payment_methods,
                },
            )
            for market in markets
        )]
        for scope, country_name, market_context in scopes:
            for document_type in ("privacy", "terms"):
                existing = await db.scalar(
                    select(LegalDocumentRevision)
                    .where(
                        LegalDocumentRevision.country_code == scope,
                        LegalDocumentRevision.document_type == document_type,
                    )
                    .order_by(LegalDocumentRevision.version.desc())
                    .limit(1)
                )
                if existing is not None:
                    # Refresh only drafts that are still managed by this seeder.
                    # Any admin save or publish makes the record human-owned.
                    if existing.status == "DRAFT":
                        actions = list(
                            (
                                await db.scalars(
                                    select(AuditLog.action).where(
                                        AuditLog.entity_type == "legal_document_revision",
                                        AuditLog.entity_id == str(existing.id),
                                    )
                                )
                            ).all()
                        )
                        seed_actions = {
                            "legal_document_starter_draft_seeded",
                            "legal_document_starter_draft_refreshed",
                        }
                        if actions and all(action in seed_actions for action in actions):
                            existing.translations = draft_translations(
                                document_type, scope, country_name, market_context
                            )
                            existing.source_references = draft_source_references(scope, document_type)
                            await db.flush()
                            await log_audit(
                                db,
                                user_id=admin.id,
                                action="legal_document_starter_draft_refreshed",
                                entity_type="legal_document_revision",
                                entity_id=str(existing.id),
                                metadata={
                                    "document_type": document_type,
                                    "country_code": scope,
                                    "version": existing.version,
                                },
                            )
                            refreshed += 1
                    continue
                draft = LegalDocumentRevision(
                    document_type=document_type,
                    country_code=scope,
                    version=1,
                    status="DRAFT",
                    translations=draft_translations(document_type, scope, country_name, market_context),
                    source_references=draft_source_references(scope, document_type),
                    created_by_id=admin.id,
                )
                db.add(draft)
                await db.flush()
                await log_audit(
                    db,
                    user_id=admin.id,
                    action="legal_document_starter_draft_seeded",
                    entity_type="legal_document_revision",
                    entity_id=str(draft.id),
                    metadata={
                        "document_type": document_type,
                        "country_code": scope,
                        "version": 1,
                    },
                )
                created += 1
        await db.commit()
    return created + refreshed


if __name__ == "__main__":
    count = asyncio.run(seed())
    print(f"Created or refreshed {count} legal draft editions. None were published.")
