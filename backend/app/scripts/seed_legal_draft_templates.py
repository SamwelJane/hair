"""Seed first-pass legal document drafts without publishing them.

Run after `alembic upgrade head` from the backend folder:
    python -m app.scripts.seed_legal_draft_templates
"""

import asyncio

from sqlalchemy import select

from app.db.session import async_session_factory
from app.models.enums import UserRole
from app.models.identity import User
from app.models.legal_documents import LegalDocumentRevision
from app.services.audit import log_audit
from app.services.legal_documents import get_active_markets
from app.services.legal_draft_templates import draft_source_references, draft_translations


async def seed() -> int:
    created = 0
    async with async_session_factory() as db:
        admin = await db.scalar(
            select(User).where(User.role == UserRole.ADMIN).order_by(User.created_at).limit(1)
        )
        markets = await get_active_markets(db)
        if admin is None:
            raise RuntimeError("Create an admin account before seeding legal drafts.")
        scopes = [("GLOBAL", None), *((market.country_code, market.country_name) for market in markets)]
        for scope, country_name in scopes:
            for document_type in ("privacy", "terms"):
                existing = await db.scalar(
                    select(LegalDocumentRevision.id)
                    .where(
                        LegalDocumentRevision.country_code == scope,
                        LegalDocumentRevision.document_type == document_type,
                    )
                    .limit(1)
                )
                if existing is not None:
                    continue
                draft = LegalDocumentRevision(
                    document_type=document_type,
                    country_code=scope,
                    version=1,
                    status="DRAFT",
                    translations=draft_translations(document_type, scope, country_name),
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
    return created


if __name__ == "__main__":
    count = asyncio.run(seed())
    print(f"Created {count} legal draft editions. None were published.")
