import secrets
import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cart import Cart, CartItem
from app.models.catalog import Product, ProductVariant
from app.models.enums import ProductStatus, StockType
from app.services.cart_breakdown import (
    CartValidationError,
    compute_variant_retail_pricing,
    get_active_deal_prices,
)
from app.services.pricing_settings import get_pricing_settings


class ProductNotFoundError(Exception):
    pass


def generate_guest_token() -> str:
    return secrets.token_urlsafe(24)


async def get_or_create_cart(db: AsyncSession, *, user_id: uuid.UUID | None, guest_token: str | None) -> Cart:
    """A cart is identified either by user_id (signed in) or an opaque
    guest_token (anonymous web/mobile client, stored client-side). Exactly
    one of user_id/guest_token should be provided by the caller."""
    if user_id is not None:
        cart = await db.scalar(
            select(Cart).where(Cart.user_id == user_id).options(selectinload(Cart.items))
        )
        if cart is not None:
            return cart
        cart = Cart(user_id=user_id)
        db.add(cart)
        await db.commit()
        await db.refresh(cart, attribute_names=["items"])
        return cart

    if guest_token is not None:
        cart = await db.scalar(
            select(Cart).where(Cart.guest_token == guest_token).options(selectinload(Cart.items))
        )
        if cart is not None:
            return cart

    new_token = guest_token or generate_guest_token()
    cart = Cart(guest_token=new_token)
    db.add(cart)
    await db.commit()
    await db.refresh(cart, attribute_names=["items"])
    return cart


async def add_item(
    db: AsyncSession, cart: Cart, *, product_id: uuid.UUID, variant_id: uuid.UUID | None, quantity: int
) -> Cart:
    product = await db.get(Product, product_id, options=[selectinload(Product.variants)])
    if product is None:
        raise ProductNotFoundError(f"Product {product_id} not found")
    if product.status != ProductStatus.PUBLISHED:
        raise CartValidationError(f"{product.name} is not currently available.")
    if product.stock_type == StockType.DISCONTINUED:
        raise CartValidationError(f"{product.name} has been discontinued.")

    variant: ProductVariant | None = None
    if variant_id is not None:
        variant = await db.get(ProductVariant, variant_id)
        if variant is None or variant.product_id != product.id:
            raise CartValidationError("Selected product option is invalid.")
    elif product.variants:
        raise CartValidationError(f"Please select an option for {product.name}.")

    existing = next(
        (i for i in cart.items if i.product_id == product_id and i.variant_id == variant_id), None
    )
    target_qty = (existing.quantity if existing is not None else 0) + quantity
    if target_qty < product.moq:
        raise CartValidationError(f"Minimum order quantity for {product.name} is {product.moq}.")
    if (
        product.stock_type == StockType.READY_TO_SHIP
        and variant is not None
        and target_qty > variant.stock_qty
    ):
        raise CartValidationError(
            f"Not enough ready stock for {product.name}. Only {variant.stock_qty} available."
        )

    if existing is not None:
        existing.quantity = target_qty
    else:
        db.add(CartItem(cart_id=cart.id, product_id=product_id, variant_id=variant_id, quantity=quantity))

    await db.commit()
    await db.refresh(cart, attribute_names=["items"])
    return cart


async def update_item_quantity(db: AsyncSession, cart: Cart, item_id: uuid.UUID, quantity: int) -> Cart:
    item = next((i for i in cart.items if i.id == item_id), None)
    if item is None:
        raise ValueError("Cart item not found")
    product = await db.get(Product, item.product_id)
    if product is None or product.status != ProductStatus.PUBLISHED or product.stock_type == StockType.DISCONTINUED:
        raise CartValidationError("This product is no longer available.")
    if quantity < product.moq:
        raise CartValidationError(f"Minimum order quantity for {product.name} is {product.moq}.")
    if product.stock_type == StockType.READY_TO_SHIP and item.variant_id is not None:
        variant = await db.get(ProductVariant, item.variant_id)
        if variant is None or quantity > variant.stock_qty:
            avail = variant.stock_qty if variant else 0
            raise CartValidationError(f"Not enough ready stock. Only {avail} available.")

    item.quantity = quantity
    await db.commit()
    await db.refresh(cart, attribute_names=["items"])
    return cart


async def remove_item(db: AsyncSession, cart: Cart, item_id: uuid.UUID) -> Cart:
    item = next((i for i in cart.items if i.id == item_id), None)
    if item is not None:
        await db.delete(item)
        await db.commit()
        await db.refresh(cart, attribute_names=["items"])
    return cart


async def clear_cart(db: AsyncSession, cart: Cart) -> Cart:
    for item in list(cart.items):
        await db.delete(item)
    await db.commit()
    await db.refresh(cart, attribute_names=["items"])
    return cart


async def merge_guest_cart_into_user_cart(db: AsyncSession, *, user_id: uuid.UUID, guest_token: str) -> Cart:
    """On login, the guest cart's items are merged into the user's existing
    cart (quantity-summed for matching product+variant lines), then the
    guest cart row is deleted. Replaces the old app's localStorage-only cart,
    which never needed a merge step since it was never server-persisted."""
    user_cart = await get_or_create_cart(db, user_id=user_id, guest_token=None)
    guest_cart = await db.scalar(
        select(Cart).where(Cart.guest_token == guest_token).options(selectinload(Cart.items))
    )
    if guest_cart is None or guest_cart.id == user_cart.id:
        return user_cart

    for guest_item in guest_cart.items:
        existing = next(
            (i for i in user_cart.items if i.product_id == guest_item.product_id and i.variant_id == guest_item.variant_id),
            None,
        )
        if existing is not None:
            existing.quantity += guest_item.quantity
        else:
            db.add(
                CartItem(
                    cart_id=user_cart.id,
                    product_id=guest_item.product_id,
                    variant_id=guest_item.variant_id,
                    quantity=guest_item.quantity,
                )
            )

    await db.delete(guest_cart)
    await db.commit()
    await db.refresh(user_cart, attribute_names=["items"])
    return user_cart


async def to_cart_out_items(db: AsyncSession, cart: Cart) -> list[dict]:
    """Enriches raw cart items with canonical retail/deal pricing and display
    data so catalog, cart, checkout summary, and order items always agree."""
    settings = await get_pricing_settings(db)
    deal_prices = await get_active_deal_prices(db, list({item.product_id for item in cart.items}))
    out = []
    for item in cart.items:
        product = await db.get(
            Product,
            item.product_id,
            options=[selectinload(Product.images), selectinload(Product.supplier)],
        )
        if product is None:
            continue
        variant = await db.get(ProductVariant, item.variant_id) if item.variant_id else None
        _, unit_price, _, _ = compute_variant_retail_pricing(
            product,
            variant,
            Decimal(settings.commission_pct),
            deal_prices.get(product.id),
            quantity=item.quantity,
        )
        variant_label = None
        if variant is not None:
            parts = [p for p in (variant.length, variant.color, variant.texture) if p]
            variant_label = " / ".join(parts) if parts else None
        image_url = product.images[0].url if product.images else None
        out.append(
            {
                "id": item.id,
                "product_id": item.product_id,
                "variant_id": item.variant_id,
                "quantity": item.quantity,
                "unit_price_usd": unit_price,
                "name": product.name,
                "slug": product.slug,
                "image_url": image_url,
                "variant_label": variant_label,
            }
        )
    return out
