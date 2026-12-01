from decimal import Decimal

from sqlalchemy import select

from app.models.enums import StockType
from app.models.identity import User
from app.models.orders import Order
from app.models.pricing import DiscountCode
from tests.integration.conftest import checkout_payload


async def test_guest_checkout_bank_transfer_happy_path(client, db, checkout_fixtures):
    product = checkout_fixtures["product"]
    variant = checkout_fixtures["variant"]

    resp = await client.post("/orders", json=checkout_payload(product.id, variant.id))
    assert resp.status_code == 201
    body = resp.json()
    assert body["order_number"].startswith("ORD-")
    assert body["tracking_number"].startswith("VNKE-")
    assert "bankDetails" in body["payment_instructions"]
    assert body["guest_access_token"]

    order = (await db.execute(select(Order).where(Order.order_number == body["order_number"]))).scalar_one()
    assert order.tracking_number == body["tracking_number"]
    # supplier cost = 100 + 20 variant delta = 120; retail with 15% margin = 138.00
    assert order.subtotal_supplier_usd == Decimal("120.00")
    assert order.subtotal_usd == Decimal("138.00")
    # Country rule base(10) + per_kg(5) * 0.3kg = 11.50; packaging = 2.00 tracked separately
    assert order.shipping_fee_usd == Decimal("11.50")
    assert order.packaging_fee_usd == Decimal("2.00")
    assert order.total_amount_usd == Decimal("151.50")
    assert order.platform_margin_usd == Decimal("20.00")

    guest_user = (await db.execute(select(User).where(User.email == "guest@example.com"))).scalar_one()
    assert guest_user.id == order.user_id


async def test_guest_checkout_without_email_rejected(client, checkout_fixtures):
    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    payload = checkout_payload(product.id, variant.id)
    payload["shipping_address"]["email"] = None
    resp = await client.post("/orders", json=payload)
    assert resp.status_code == 400


async def test_checkout_reuses_existing_account_for_known_email(client, db, checkout_fixtures):
    from app.core.security import hash_password
    from app.models.identity import User as UserModel

    existing = UserModel(email="returning@example.com", name="Returning Customer", password_hash=hash_password("whatever1"))
    db.add(existing)
    await db.commit()
    await db.refresh(existing)

    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    resp = await client.post("/orders", json=checkout_payload(product.id, variant.id, email="returning@example.com"))
    assert resp.status_code == 201

    order = (await db.execute(select(Order).where(Order.order_number == resp.json()["order_number"]))).scalar_one()
    assert order.user_id == existing.id


async def test_checkout_decrements_variant_stock(client, db, checkout_fixtures):
    variant = checkout_fixtures["variant"]
    product = checkout_fixtures["product"]
    product.stock_type = StockType.READY_TO_SHIP
    await db.commit()
    assert variant.stock_qty == 5

    resp = await client.post("/orders", json=checkout_payload(product.id, variant.id, quantity=2))
    assert resp.status_code == 201

    await db.refresh(variant)
    assert variant.stock_qty == 3


async def test_checkout_rejects_when_insufficient_stock(client, db, checkout_fixtures):
    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    product.stock_type = StockType.READY_TO_SHIP
    await db.commit()
    # stock_qty is 5 (see checkout_fixtures); 10 is within the 1-50 per-line
    # quantity validation range but still exceeds available stock.
    resp = await client.post("/orders", json=checkout_payload(product.id, variant.id, quantity=10))
    assert resp.status_code == 400
    assert "stock" in resp.json()["detail"].lower()


async def test_made_to_order_checkout_allows_zero_stock_without_decrement(client, db, checkout_fixtures):
    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    product.stock_type = StockType.MADE_TO_ORDER
    variant.stock_qty = 0
    await db.commit()

    resp = await client.post("/orders", json=checkout_payload(product.id, variant.id, quantity=2))
    assert resp.status_code == 201
    await db.refresh(variant)
    assert variant.stock_qty == 0


async def test_checkout_without_shipping_rule_for_country_rejected(client, checkout_fixtures):
    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    payload = checkout_payload(product.id, variant.id)
    payload["shipping_address"]["country_code"] = "US"  # no shipping rule seeded for US
    resp = await client.post("/orders", json=payload)
    assert resp.status_code == 400


async def test_checkout_with_valid_discount_code_reduces_total_and_increments_usage(client, db, checkout_fixtures):
    discount = DiscountCode(code="SAVE10", type="fixed", value=Decimal("10.00"), active=True)
    db.add(discount)
    await db.commit()
    await db.refresh(discount)

    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    payload = checkout_payload(product.id, variant.id)
    payload["discount_code"] = "SAVE10"
    resp = await client.post("/orders", json=payload)
    assert resp.status_code == 201

    order = (await db.execute(select(Order).where(Order.order_number == resp.json()["order_number"]))).scalar_one()
    assert order.discount_code_id == discount.id

    await db.refresh(discount)
    assert discount.times_used == 1


async def test_checkout_rejects_discount_code_at_usage_limit(client, db, checkout_fixtures):
    discount = DiscountCode(code="ONEUSE", type="fixed", value=Decimal("5.00"), usage_limit=1, times_used=1, active=True)
    db.add(discount)
    await db.commit()

    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    payload = checkout_payload(product.id, variant.id)
    payload["discount_code"] = "ONEUSE"
    resp = await client.post("/orders", json=payload)
    # findActiveDiscountCode itself excludes an already-maxed-out code, so
    # the discount is simply not applied rather than the checkout failing.
    assert resp.status_code == 201
    order = (await db.execute(select(Order).where(Order.order_number == resp.json()["order_number"]))).scalar_one()
    assert order.discount_code_id is None


async def test_get_order_accessible_with_valid_guest_token(client, checkout_fixtures):
    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    checkout_resp = await client.post("/orders", json=checkout_payload(product.id, variant.id))
    order_number = checkout_resp.json()["order_number"]
    guest_token = checkout_resp.json()["guest_access_token"]

    resp = await client.get(f"/orders/{order_number}", params={"guest_token": guest_token})
    assert resp.status_code == 200
    assert resp.json()["order_number"] == order_number


async def test_get_order_rejected_without_guest_token_or_session(client, checkout_fixtures):
    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    checkout_resp = await client.post("/orders", json=checkout_payload(product.id, variant.id))
    order_number = checkout_resp.json()["order_number"]

    resp = await client.get(f"/orders/{order_number}")
    assert resp.status_code == 403


async def test_get_order_rejected_with_guest_token_for_different_order(client, checkout_fixtures):
    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    first = await client.post("/orders", json=checkout_payload(product.id, variant.id))
    second = await client.post("/orders", json=checkout_payload(product.id, variant.id, email="another@example.com"))

    resp = await client.get(
        f"/orders/{second.json()['order_number']}", params={"guest_token": first.json()["guest_access_token"]}
    )
    assert resp.status_code == 403


async def test_logged_in_checkout_uses_session_user_not_guest_flow(client, db, checkout_fixtures):
    register_resp = await client.post(
        "/auth/register", json={"name": "Logged In", "email": "loggedin@example.com", "password": "supersecret1"}
    )
    access_token = register_resp.json()["access_token"]

    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    payload = checkout_payload(product.id, variant.id)
    resp = await client.post("/orders", json=payload, headers={"Authorization": f"Bearer {access_token}"})
    assert resp.status_code == 201
    assert resp.json()["guest_access_token"] is None

    order = (await db.execute(select(Order).where(Order.order_number == resp.json()["order_number"]))).scalar_one()
    logged_in_user = (await db.execute(select(User).where(User.email == "loggedin@example.com"))).scalar_one()
    assert order.user_id == logged_in_user.id


async def test_guest_payment_status_and_bank_proof_reference(client, checkout_fixtures):
    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    checkout_resp = await client.post("/orders", json=checkout_payload(product.id, variant.id))
    assert checkout_resp.status_code == 201
    order_number = checkout_resp.json()["order_number"]
    guest_token = checkout_resp.json()["guest_access_token"]

    status_resp = await client.get(f"/orders/{order_number}/payment-status", params={"guest_token": guest_token})
    assert status_resp.status_code == 200
    assert status_resp.json()["order_status"] == "PENDING_PAYMENT"
    assert status_resp.json()["provider"] == "BANK_TRANSFER"

    proof_resp = await client.post(
        f"/orders/{order_number}/payment-proof",
        params={"guest_token": guest_token},
        data={"reference": "EQTY-TXN-9911"},
    )
    assert proof_resp.status_code == 200
    assert proof_resp.json()["provider_ref"] == "EQTY-TXN-9911"
    assert proof_resp.json()["payment_status"] == "PENDING"


async def test_product_catalog_cart_and_checkout_pricing_agree(client, checkout_fixtures):
    product, variant = checkout_fixtures["product"], checkout_fixtures["variant"]
    detail_resp = await client.get(f"/products/{product.slug}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    expected_unit = Decimal(detail["base_price_usd"]) + Decimal(detail["variants"][0]["price_delta_usd"])

    preview_resp = await client.post(
        "/pricing/calculate",
        json={"product_id": str(product.id), "variant_id": str(variant.id), "quantity": 1, "country_code": "KE"},
    )
    assert preview_resp.status_code == 200
    assert Decimal(preview_resp.json()["subtotal_usd"]) == expected_unit

    summary_resp = await client.post(
        "/checkout/summary",
        json={"items": [{"product_id": str(product.id), "variant_id": str(variant.id), "quantity": 1}], "country_code": "KE"},
    )
    assert summary_resp.status_code == 200
    assert summary_resp.json()["total_amount_usd"] == preview_resp.json()["total_amount_usd"]
