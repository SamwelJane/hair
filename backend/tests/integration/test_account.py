from sqlalchemy import select

from app.core.security import create_access_token
from app.models.identity import User
from app.models.orders import Order
from tests.integration.conftest import checkout_payload


async def _register(client, email="customer@example.com") -> str:
    resp = await client.post("/auth/register", json={"name": "Cust", "email": email, "password": "supersecret1"})
    assert resp.status_code == 201
    return resp.json()["access_token"]


async def test_export_requires_auth(client):
    resp = await client.get("/account/export")
    assert resp.status_code == 401


async def test_export_includes_own_orders_addresses_reviews(client, checkout_fixtures):
    token = await _register(client)
    headers = {"Authorization": f"Bearer {token}"}

    await client.post(
        "/orders",
        json=checkout_payload(checkout_fixtures["product"].id, checkout_fixtures["variant"].id),
        headers=headers,
    )
    await client.post(
        "/addresses",
        json={"full_name": "Cust", "line1": "1 Main St", "city": "Nairobi", "country_code": "KE", "phone": "+254700000000"},
        headers=headers,
    )

    resp = await client.get("/account/export", headers=headers)
    assert resp.status_code == 200
    assert resp.headers["content-disposition"] == 'attachment; filename="my-hiar-business-data.json"'
    body = resp.json()
    assert body["user"]["email"] == "customer@example.com"
    assert len(body["orders"]) == 1
    assert len(body["orders"][0]["items"]) == 1
    assert len(body["orders"][0]["payments"]) == 1
    assert len(body["addresses"]) == 1
    assert body["reviews"] == []


async def test_deactivate_own_account_locks_out_subsequent_requests(client):
    token = await _register(client)
    headers = {"Authorization": f"Bearer {token}"}

    resp = await client.post("/account/deactivate", headers=headers)
    assert resp.status_code == 204

    me_resp = await client.get("/auth/me", headers=headers)
    assert me_resp.status_code == 401


async def test_account_erasure_request_requires_admin_review_and_redacts_account(
    client, db, admin_user, checkout_fixtures
):
    customer_token = await _register(client, "erase-me@example.com")
    customer_headers = {"Authorization": f"Bearer {customer_token}"}
    order_response = await client.post(
        "/orders",
        headers=customer_headers,
        json=checkout_payload(checkout_fixtures["product"].id, checkout_fixtures["variant"].id),
    )
    assert order_response.status_code == 201
    order = (await db.execute(select(Order).where(Order.order_number == order_response.json()["order_number"]))).scalar_one()
    requested = await client.post("/account/erasure-request", headers=customer_headers)
    assert requested.status_code == 201
    request_id = requested.json()["id"]

    duplicate = await client.post("/account/erasure-request", headers=customer_headers)
    assert duplicate.status_code == 409

    admin_headers = {"Authorization": f"Bearer {create_access_token(admin_user.id)}"}
    queue = await client.get("/admin/privacy/requests?status=PENDING", headers=admin_headers)
    assert queue.status_code == 200
    assert any(row["id"] == request_id for row in queue.json())

    customer = (await db.execute(select(User).where(User.email == "erase-me@example.com"))).scalar_one()
    fulfillment = await client.post(
        f"/admin/privacy/requests/{request_id}/resolve",
        headers=admin_headers,
        json={"decision": "fulfill", "resolution_note": "No active legal retention hold; request fulfilled."},
    )
    assert fulfillment.status_code == 200
    assert fulfillment.json()["status"] == "FULFILLED"
    await db.refresh(customer)
    await db.refresh(order)
    assert customer.email.endswith("@privacy.invalid")
    assert customer.is_active is False
    assert order.shipping_address.get("address_redacted") is True
    assert "email" not in order.shipping_address
    assert (await client.get("/auth/me", headers=customer_headers)).status_code == 401
