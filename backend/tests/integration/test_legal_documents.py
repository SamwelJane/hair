from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.legal_documents import LegalDocumentRevision
from app.models.pricing import CountryShippingRule
from app.services.country_catalog import ensure_country_seed_data


def _translation(title: str, locale: str) -> dict:
    return {
        "title": f"{title} ({locale})",
        "summary": "Reviewed draft language for this destination.",
        "sections": [
            {
                "heading": f"Rules for {locale}",
                "paragraphs": ["This edition describes the terms for the selected market."],
                "bullets": [],
            }
        ],
    }


def _payload(country_code: str, document_type: str = "terms", title: str = "Edition") -> dict:
    return {
        "document_type": document_type,
        "country_code": country_code,
        "translations": {locale: _translation(title, locale) for locale in ("en", "fr", "vi")},
        "source_references": [
            {"label": "Official legal source", "url": "https://example.org/legal-source"}
        ],
        "effective_date": date.today().isoformat(),
    }


async def _active_markets(db: AsyncSession, admin_user) -> None:
    await ensure_country_seed_data(db, admin_user.id)
    for code in ("KE", "CM"):
        market = await db.scalar(
            select(CountryShippingRule).where(CountryShippingRule.country_code == code)
        )
        assert market is not None
        market.is_active = True
        market.is_market_ready = True
    await db.commit()


async def test_public_legal_lookup_uses_country_then_global_fallback(client, db, admin_user):
    await _active_markets(db, admin_user)
    admin_headers = {"Authorization": f"Bearer {create_access_token(admin_user.id)}"}

    missing = await client.get("/legal/terms", params={"country_code": "KE", "locale": "en"})
    assert missing.status_code == 404

    global_draft = await client.put(
        "/admin/legal-documents", json=_payload("GLOBAL"), headers=admin_headers
    )
    assert global_draft.status_code == 200
    global_publish = await client.post(
        f"/admin/legal-documents/{global_draft.json()['id']}/publish",
        json={"review_confirmed": True},
        headers=admin_headers,
    )
    assert global_publish.status_code == 200

    country_draft = await client.put(
        "/admin/legal-documents", json=_payload("KE", title="Kenya Terms"), headers=admin_headers
    )
    assert country_draft.status_code == 200
    # Drafts must never leak to a customer. Kenya still resolves to the global edition.
    fallback = await client.get("/legal/terms", params={"country_code": "KE", "locale": "fr"})
    assert fallback.status_code == 200
    assert fallback.json()["is_global_fallback"] is True
    assert fallback.json()["translation"]["title"] == "Edition (fr)"

    country_publish = await client.post(
        f"/admin/legal-documents/{country_draft.json()['id']}/publish",
        json={"review_confirmed": True},
        headers=admin_headers,
    )
    assert country_publish.status_code == 200
    localized = await client.get("/legal/terms", params={"country_code": "KE", "locale": "vi"})
    assert localized.status_code == 200
    assert localized.json()["is_global_fallback"] is False
    assert localized.json()["translation"]["title"] == "Kenya Terms (vi)"

    cameroon = await client.get("/legal/terms", params={"country_code": "CM", "locale": "en"})
    assert cameroon.status_code == 200
    assert cameroon.json()["is_global_fallback"] is True


async def test_admin_publish_requires_all_languages_and_review_confirmation(client, db, admin_user):
    await _active_markets(db, admin_user)
    headers = {"Authorization": f"Bearer {create_access_token(admin_user.id)}"}

    response = await client.put(
        "/admin/legal-documents",
        json={
            **_payload("KE", document_type="privacy"),
            "translations": {"en": _translation("Privacy", "en")},
        },
        headers=headers,
    )
    assert response.status_code == 200

    not_reviewed = await client.post(
        f"/admin/legal-documents/{response.json()['id']}/publish",
        json={"review_confirmed": False},
        headers=headers,
    )
    assert not_reviewed.status_code == 422

    incomplete = await client.post(
        f"/admin/legal-documents/{response.json()['id']}/publish",
        json={"review_confirmed": True},
        headers=headers,
    )
    assert incomplete.status_code == 422


async def test_legal_editions_are_admin_only_and_revisions_are_preserved(client, db, admin_user):
    await _active_markets(db, admin_user)
    anonymous = await client.get("/admin/legal-documents")
    assert anonymous.status_code == 401
    headers = {"Authorization": f"Bearer {create_access_token(admin_user.id)}"}

    first = await client.put(
        "/admin/legal-documents", json=_payload("KE", title="First"), headers=headers
    )
    assert first.status_code == 200
    publish_first = await client.post(
        f"/admin/legal-documents/{first.json()['id']}/publish",
        json={"review_confirmed": True},
        headers=headers,
    )
    assert publish_first.status_code == 200

    second = await client.put(
        "/admin/legal-documents", json=_payload("KE", title="Second"), headers=headers
    )
    assert second.status_code == 200
    assert second.json()["version"] == 2
    assert second.json()["status"] == "DRAFT"

    publish_second = await client.post(
        f"/admin/legal-documents/{second.json()['id']}/publish",
        json={"review_confirmed": True},
        headers=headers,
    )
    assert publish_second.status_code == 200
    revisions = list(
        (
            await db.scalars(
                select(LegalDocumentRevision)
                .where(LegalDocumentRevision.document_type == "terms")
                .order_by(LegalDocumentRevision.version)
            )
        ).all()
    )
    assert [revision.status for revision in revisions] == ["SUPERSEDED", "PUBLISHED"]
