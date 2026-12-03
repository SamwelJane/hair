import uuid

from sqlalchemy import select

from app.core.security import create_access_token, hash_password
from app.models.enums import PaymentProviderType, PaymentStatus, UserRole
from app.models.homepage import HomepageBanner
from app.models.identity import User
from app.models.payments import Payment
from app.services.country_catalog import ensure_country_seed_data
from tests.integration.conftest import activate_test_markets


async def test_unverified_market_is_hidden_and_checkout_is_blocked(client, db, admin_user):
    await ensure_country_seed_data(db, admin_user.id)
    await db.commit()

    countries = await client.get("/countries")
    assert countries.status_code == 200
    assert countries.json() == []

    summary = await client.post(
        "/checkout/summary",
        json={"items": [{"product_id": str(uuid.uuid4()), "quantity": 1}], "country_code": "CM"},
    )
    assert summary.status_code == 400
    assert "not available" in summary.json()["detail"]


async def test_countries_catalog_lists_all_ten_corridors(client, db, admin_user):
    await activate_test_markets(db, admin_user.id)
    await db.commit()

    resp = await client.get("/countries")
    assert resp.status_code == 200
    rows = resp.json()
    codes = {r["country_code"] for r in rows}
    assert codes == {"KE", "CM", "GH", "CI", "GN", "SN", "ZA", "GA", "CG", "CD"}

    cm = next(r for r in rows if r["country_code"] == "CM")
    assert cm["currency_code"] == "XAF"
    assert cm["currency_symbol"] == "FCFA"
    assert cm["default_locale"] == "fr"
    assert float(cm["exchange_rate"]) > 600


async def test_cameroon_checkout_creates_vncm_tracking_and_xaf_total(client, db, checkout_fixtures, admin_user):
    await activate_test_markets(db, admin_user.id)
    await db.commit()

    product = checkout_fixtures["product"]
    variant = checkout_fixtures["variant"]

    summary_resp = await client.post(
        "/checkout/summary",
        json={
            "items": [{"product_id": str(product.id), "variant_id": str(variant.id), "quantity": 1}],
            "country_code": "CM",
        },
    )
    assert summary_resp.status_code == 200
    summary = summary_resp.json()
    assert summary["currency_code"] == "XAF"
    assert summary["currency_symbol"] == "FCFA"
    assert float(summary["total_amount_local"]) > 50000

    checkout_resp = await client.post(
        "/orders",
        json={
            "items": [{"product_id": str(product.id), "variant_id": str(variant.id), "quantity": 1}],
            "shipping_address": {
                "full_name": "Amina Ndongo",
                "email": "amina@example.cm",
                "line1": "Rue Akwa",
                "city": "Douala",
                "country_code": "CM",
                "phone": "+237677000111",
            },
            "payment_method": "MOBILE_MONEY",
        },
    )
    assert checkout_resp.status_code == 201
    body = checkout_resp.json()
    assert body["order_number"].startswith("ORD-CM-")
    assert body["tracking_number"].startswith("VNCM-")
    assert body["currency_code"] == "XAF"
    assert "mobileMoneyRails" in body["payment_instructions"]


async def test_external_shipment_ghana_and_cross_country_consolidation_guard(
    client, db, warehouse_user, vn_warehouse, checkout_fixtures, admin_user
):
    await activate_test_markets(db, admin_user.id)
    await db.commit()

    headers = {"Authorization": f"Bearer {create_access_token(warehouse_user.id)}"}
    ext_resp = await client.post(
        "/warehouse/external-shipments",
        headers=headers,
        json={
            "customer_name": "Kwame Mensah",
            "customer_phone": "+233244000111",
            "destination_country_code": "GH",
            "weight_grams": 500,
        },
    )
    assert ext_resp.status_code == 201
    ext_data = ext_resp.json()
    assert ext_data["tracking_number"].startswith("VNGH-EXT-")
    assert ext_data["destination_country_code"] == "GH"

    con_resp = await client.post(
        "/warehouse/consolidations",
        headers=headers,
        json={"origin_warehouse_id": str(vn_warehouse.id), "destination_country_code": "CM"},
    )
    assert con_resp.status_code == 201
    con_id = con_resp.json()["id"]

    # Try adding Ghana package to Cameroon consolidation -> rejected
    from app.models.enums import PackageQCStatus, PackageStatus
    from app.models.packages import Package

    gh_pkg = (
        await db.execute(select(Package).where(Package.external_shipment_id == ext_data["id"]))
    ).scalar_one()
    gh_pkg.qc_status = PackageQCStatus.PASSED
    gh_pkg.status = PackageStatus.READY_FOR_CONSOLIDATION
    await db.commit()

    add_resp = await client.post(
        f"/warehouse/consolidations/{con_id}/packages",
        headers=headers,
        json={"package_id": str(gh_pkg.id)},
    )
    assert add_resp.status_code == 400
    assert "does not match consolidation corridor" in add_resp.json()["detail"]


async def test_country_rep_is_scoped_to_assigned_country_only(client, db, checkout_fixtures, admin_user):
    await activate_test_markets(db, admin_user.id)
    rep_cm = User(
        email="rep-cm@example.com",
        name="Cameroon Rep",
        password_hash=hash_password("RepPass123!"),
        role=UserRole.COUNTRY_REP,
        assigned_country_code="CM",
        preferred_locale="fr",
        preferred_country_code="CM",
    )
    db.add(rep_cm)
    await db.commit()
    await db.refresh(rep_cm)

    product = checkout_fixtures["product"]
    variant = checkout_fixtures["variant"]

    # Place 1 KE order (bank transfer) and 1 CM order (mobile money)
    ke_resp = await client.post(
        "/orders",
        json={
            "items": [{"product_id": str(product.id), "variant_id": str(variant.id), "quantity": 1}],
            "shipping_address": {
                "full_name": "Jane KE",
                "email": "jane@example.ke",
                "line1": "Westlands",
                "city": "Nairobi",
                "country_code": "KE",
                "phone": "+254711000111",
            },
            "payment_method": "BANK_TRANSFER",
        },
    )
    cm_resp = await client.post(
        "/orders",
        json={
            "items": [{"product_id": str(product.id), "variant_id": str(variant.id), "quantity": 1}],
            "shipping_address": {
                "full_name": "Paul CM",
                "email": "paul@example.cm",
                "line1": "Bonapriso",
                "city": "Douala",
                "country_code": "CM",
                "phone": "+237677111222",
            },
            "payment_method": "MOBILE_MONEY",
        },
    )
    assert ke_resp.status_code == 201
    assert cm_resp.status_code == 201

    payments = (await db.execute(select(Payment).order_by(Payment.created_at))).scalars().all()
    ke_pay = next(p for p in payments if p.provider == PaymentProviderType.BANK_TRANSFER)
    cm_pay = next(p for p in payments if p.provider == PaymentProviderType.MOBILE_MONEY)

    rep_headers = {"Authorization": f"Bearer {create_access_token(rep_cm.id)}"}
    list_resp = await client.get("/warehouse/payments", headers=rep_headers)
    assert list_resp.status_code == 200
    returned_ids = {p["id"] for p in list_resp.json()}
    assert str(cm_pay.id) in returned_ids
    assert str(ke_pay.id) not in returned_ids

    # Trying to confirm KE payment -> 403
    forbidden = await client.post(f"/warehouse/payments/{ke_pay.id}/confirm", headers=rep_headers)
    assert forbidden.status_code == 403

    # Confirming CM payment -> 200 & Payment.status == SUCCESS
    ok = await client.post(f"/warehouse/payments/{cm_pay.id}/confirm", headers=rep_headers)
    assert ok.status_code == 200
    await db.refresh(cm_pay)
    assert cm_pay.status == PaymentStatus.SUCCESS


async def test_localized_catalog_banners_and_preferences(client, db, checkout_fixtures, admin_user):
    await activate_test_markets(db, admin_user.id)
    product = checkout_fixtures["product"]
    product.translations = {
        "fr": {"name": "Perruque Ondulée Luxe", "description": "Cheveux vietnamiens 100% bruts"},
        "vi": {"name": "Tóc Giả Gợn Sóng Cao Cấp", "description": "Tóc thật Việt Nam tuyển chọn"},
    }
    banner = HomepageBanner(
        image_url="https://example.com/banner.jpg",
        headline="Raw Hair",
        translations={"fr": {"headline": "Cheveux Bruts"}, "vi": {"headline": "Tóc Thật"}},
        sort_order=0,
        is_active=True,
    )
    db.add(banner)
    buyer = User(
        email="locale-buyer@example.com",
        name="Locale Buyer",
        password_hash=hash_password("BuyerPass123!"),
        role=UserRole.CUSTOMER,
    )
    db.add(buyer)
    await db.commit()
    await db.refresh(buyer)

    fr_prod = await client.get(f"/products/{product.slug}?lang=fr")
    assert fr_prod.status_code == 200
    assert fr_prod.json()["name"] == "Perruque Ondulée Luxe"

    vi_home = await client.get("/homepage", headers={"Accept-Language": "vi"})
    assert vi_home.status_code == 200
    assert vi_home.json()["banners"][0]["headline"] == "Tóc Thật"

    buyer_headers = {"Authorization": f"Bearer {create_access_token(buyer.id)}"}
    pref_resp = await client.patch(
        "/auth/preferences",
        headers=buyer_headers,
        json={"preferred_locale": "fr", "preferred_country_code": "SN"},
    )
    assert pref_resp.status_code == 200
    assert pref_resp.json()["preferred_locale"] == "fr"
    assert pref_resp.json()["preferred_country_code"] == "SN"
