from app.core.security import create_access_token, hash_password
from app.models.enums import UserRole
from app.models.identity import User
from app.services.country_catalog import ensure_country_seed_data


async def test_auto_translating_chat_preserves_privacy_and_translates_messages(
    client, db, checkout_fixtures, admin_user
):
    await ensure_country_seed_data(db, admin_user.id)
    supplier = checkout_fixtures["supplier"]
    product = checkout_fixtures["product"]

    supplier_user = User(
        email="supplier-vi@example.com",
        name="Hanoi Factory Manager",
        password_hash=hash_password("SupplierPass123!"),
        role=UserRole.SUPPLIER,
        preferred_locale="vi",
    )
    buyer_cm = User(
        email="buyer-fr@example.cm",
        name="Chantal Douala",
        password_hash=hash_password("BuyerPass123!"),
        role=UserRole.CUSTOMER,
        preferred_locale="fr",
        preferred_country_code="CM",
    )
    other_buyer = User(
        email="intruder@example.com",
        name="Intruder",
        password_hash=hash_password("BuyerPass123!"),
        role=UserRole.CUSTOMER,
    )
    db.add_all([supplier_user, buyer_cm, other_buyer])
    await db.flush()
    supplier.user_id = supplier_user.id
    await db.commit()

    buyer_headers = {"Authorization": f"Bearer {create_access_token(buyer_cm.id)}"}
    sup_headers = {"Authorization": f"Bearer {create_access_token(supplier_user.id)}"}
    other_headers = {"Authorization": f"Bearer {create_access_token(other_buyer.id)}"}

    # French buyer opens negotiation thread on a product
    create_resp = await client.post(
        "/chat/threads?lang=fr",
        headers=buyer_headers,
        json={
            "thread_type": "PRODUCT_NEGOTIATION",
            "product_id": str(product.id),
            "country_code": "CM",
            "initial_message": "Bonjour, combien pour raw vietnamese hair wholesale price?",
            "source_language": "fr",
        },
    )
    assert create_resp.status_code == 201
    thread_data = create_resp.json()
    thread_id = thread_data["thread"]["id"]
    # Supplier name must stay masked for customer
    assert thread_data["thread"]["counterpart_alias"] == "Spécialiste Cheveux Vietnam"

    # Unrelated buyer cannot read the thread -> 403
    forbidden = await client.get(f"/chat/threads/{thread_id}/messages", headers=other_headers)
    assert forbidden.status_code == 403

    # Buyer cannot attach an official quote -> 403
    quote_forbidden = await client.post(
        f"/chat/threads/{thread_id}/messages",
        headers=buyer_headers,
        json={"body": "Please discount", "quoted_unit_price_usd": "85.00"},
    )
    assert quote_forbidden.status_code == 403

    # Supplier lists threads in Vietnamese and sees masked buyer alias
    sup_list = await client.get("/chat/threads?lang=vi", headers=sup_headers)
    assert sup_list.status_code == 200
    assert len(sup_list.json()) == 1
    assert sup_list.json()[0]["counterpart_alias"] == "Khách hàng (CM)"

    # Supplier views thread in Vietnamese -> translated message present
    sup_msgs = await client.get(f"/chat/threads/{thread_id}/messages?lang=vi", headers=sup_headers)
    assert sup_msgs.status_code == 200
    first_msg = sup_msgs.json()["messages"][0]
    assert first_msg["source_language"] == "fr"
    assert "fr" in first_msg["translations"]
    assert "vi" in first_msg["translations"]
    assert "en" in first_msg["translations"]

    # Supplier replies in Vietnamese with official wholesale quote
    reply_resp = await client.post(
        f"/chat/threads/{thread_id}/messages?lang=vi",
        headers=sup_headers,
        json={
            "body": "Xin chào, giá sỉ cho bó tóc thô Việt Nam là $95.00",
            "source_language": "vi",
            "quoted_unit_price_usd": "95.00",
            "quoted_moq": 5,
        },
    )
    assert reply_resp.status_code == 201

    # Buyer fetches messages in French -> receives French translation + keeps original text
    buyer_view = await client.get(f"/chat/threads/{thread_id}/messages?lang=fr", headers=buyer_headers)
    assert buyer_view.status_code == 200
    msgs = buyer_view.json()["messages"]
    assert len(msgs) == 2
    reply_msg = msgs[1]
    assert reply_msg["source_language"] == "vi"
    assert reply_msg["original_text"].startswith("Xin chào")
    assert "$95.00" in reply_msg["translated_text"]
    assert reply_msg["quoted_unit_price_usd"] == "95.00"
    assert reply_msg["quoted_moq"] == 5
    # Supplier alias remains whitelabeled
    assert reply_msg["sender_alias"] == "Spécialiste Cheveux Vietnam"
