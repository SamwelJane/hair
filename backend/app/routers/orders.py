import secrets
from decimal import Decimal

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_user, get_current_user_optional, get_db
from app.core.rate_limit import get_client_ip, rate_limit
from app.core.security import (
    create_guest_order_access_token,
    hash_password,
    verify_guest_order_access_token,
)
from app.integrations import bank_transfer, mpesa_daraja
from app.integrations.cloudinary_client import InvalidImageError, upload_image
from app.models.catalog import ProductVariant
from app.models.enums import (
    OrderStatus,
    PackageStatus,
    PaymentProviderType,
    PaymentStatus,
    StockType,
    UserRole,
)
from app.models.identity import User
from app.models.orders import Order, OrderItem, OrderStatusHistory
from app.models.payments import Payment
from app.models.pricing import CountryShippingRule, DiscountCode
from app.schemas.orders import (
    CheckoutRequest,
    CheckoutResponse,
    OrderItemOut,
    OrderListItemOut,
    OrderListOut,
    OrderOut,
    OrderPackageOut,
    PaymentProofOut,
    PaymentStatusOut,
)
from app.services import cart_breakdown as cart_breakdown_service
from app.services import order_state_machine
from app.services.audit import log_audit
from app.services.country_catalog import (
    COUNTRY_DEFAULTS_MAP,
    MarketNotReadyError,
    get_checkout_country_rule,
)
from app.services.exchange_rate import (
    ExchangeRateUnavailableError,
    convert_usd_to_currency,
    get_effective_usd_to_currency_rate,
    get_effective_usd_to_kes_rate,
)
from app.services.order_numbering import generate_order_number
from app.services.tracking_numbering import generate_order_tracking_number

router = APIRouter(prefix="/orders", tags=["orders"])

ORDER_LIST_PAGE_SIZE = 20


@router.post("", response_model=CheckoutResponse, status_code=status.HTTP_201_CREATED)
async def checkout(
    payload: CheckoutRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> CheckoutResponse:
    is_guest = current_user is None
    client_ip = get_client_ip(dict(request.headers), request.client.host if request.client else None)

    if current_user is not None:
        user_id = current_user.id
        checkout_rate_key = f"create-order:{user_id}"
        failure_rate_key = f"mpesa-failures:{user_id}"
    else:
        if payload.shipping_address.email is None:
            raise HTTPException(status_code=400, detail="Email is required to check out as a guest.")

        normalized_email = payload.shipping_address.email.strip().lower()
        if not await rate_limit(f"guest-checkout:{client_ip}:{normalized_email}", limit=10, window_seconds=600):
            raise HTTPException(status_code=429, detail="Too many checkout attempts. Please wait a few minutes and try again.")

        existing = await db.scalar(select(User).where(User.email == normalized_email))
        if existing is not None:
            if existing.role != UserRole.CUSTOMER:
                raise HTTPException(status_code=400, detail="Please sign in to place an order with this account.")
            user_id = existing.id
        else:
            guest_user = User(
                email=normalized_email,
                name=payload.shipping_address.full_name,
                phone=payload.shipping_address.phone,
                preferred_country_code=payload.shipping_address.country_code.strip().upper(),
                # Not a usable credential - guests never log in with it.
                password_hash=hash_password(secrets.token_hex(32)),
            )
            db.add(guest_user)
            await db.flush()
            user_id = guest_user.id

        checkout_rate_key = f"guest-create-order:{client_ip}:{normalized_email}"
        failure_rate_key = f"guest-mpesa-failures:{client_ip}:{normalized_email}"

    if not await rate_limit(checkout_rate_key, limit=10, window_seconds=600):
        raise HTTPException(status_code=429, detail="Too many checkout attempts. Please wait a few minutes and try again.")

    country_code = payload.shipping_address.country_code.strip().upper()
    try:
        country_rule = await get_checkout_country_rule(db, country_code)
    except MarketNotReadyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if payload.payment_method == "MPESA" and country_code != "KE":
        raise HTTPException(
            status_code=400,
            detail="M-Pesa STK Push is only available for Kenya (KE). Please select Mobile Money or Bank Transfer.",
        )

    if payload.payment_method == "MPESA" and not payload.mpesa_phone:
        raise HTTPException(status_code=400, detail="Phone number is required for M-Pesa.")

    if payload.payment_method == "MPESA" and payload.mpesa_phone and not await rate_limit(
        f"stk-push:{payload.mpesa_phone}", limit=3, window_seconds=600
    ):
        raise HTTPException(
            status_code=429, detail="Too many M-Pesa prompts sent to this number recently. Please wait and try again."
        )

    try:
        result = await cart_breakdown_service.calculate_cart_breakdown(
            db,
            [
                cart_breakdown_service.CartLineInput(
                    product_id=item.product_id, variant_id=item.variant_id, quantity=item.quantity
                )
                for item in payload.items
            ],
            country_code,
            payload.discount_code,
        )
    except (
        cart_breakdown_service.ShippingRuleNotFoundError,
        cart_breakdown_service.ProductNotFoundError,
        cart_breakdown_service.CartValidationError,
    ) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    breakdown, resolved_lines, applied_discount = result.breakdown, result.resolved_lines, result.applied_discount

    default_cfg = COUNTRY_DEFAULTS_MAP.get(country_code)
    currency_code = country_rule.currency_code if country_rule else str(default_cfg["currency_code"]) if default_cfg else "KES"
    currency_symbol = (
        country_rule.currency_symbol if country_rule else str(default_cfg["currency_symbol"]) if default_cfg else "KSh"
    )
    decimal_places = country_rule.decimal_places if country_rule else int(default_cfg["decimal_places"]) if default_cfg else 0
    spread_pct = Decimal(country_rule.fx_spread_pct) if country_rule else Decimal(0)

    try:
        exchange_rate, _, _, _ = await get_effective_usd_to_currency_rate(
            db, currency_code, spread_pct=spread_pct
        )
        if currency_code != "KES":
            kes_rate, _, _, _ = await get_effective_usd_to_kes_rate(db)
        else:
            kes_rate = exchange_rate
    except ExchangeRateUnavailableError as exc:
        raise HTTPException(status_code=503, detail="Checkout pricing is temporarily unavailable.") from exc
    total_amount_local = convert_usd_to_currency(
        breakdown.total_amount_usd, exchange_rate, decimal_places=decimal_places
    )
    if currency_code == "KES":
        total_amount_kes = total_amount_local
    else:
        total_amount_kes = convert_usd_to_currency(breakdown.total_amount_usd, kes_rate, decimal_places=0)

    order_number = generate_order_number(country_code)
    # Generated once, here, and never regenerated afterwards - see
    # docs/VNKE_ROADMAP.md Phase 3 for why this must happen at order
    # creation rather than whenever a warehouse later touches the package.
    tracking_number = await generate_order_tracking_number(db, country_code=country_code)

    order = Order(
        order_number=order_number,
        tracking_number=tracking_number,
        user_id=user_id,
        status=OrderStatus.PENDING_PAYMENT,
        subtotal_usd=breakdown.subtotal_usd,
        shipping_fee_usd=breakdown.shipping_fee_usd,
        handling_fee_usd=breakdown.handling_fee_usd,
        packaging_fee_usd=breakdown.packaging_fee_usd,
        customs_estimate_usd=breakdown.customs_estimate_usd,
        subtotal_supplier_usd=breakdown.supplier_subtotal_usd,
        platform_margin_usd=breakdown.platform_margin_usd,
        discount_code_id=applied_discount.id if applied_discount else None,
        total_amount_usd=breakdown.total_amount_usd,
        exchange_rate_applied=exchange_rate,
        total_amount_kes=total_amount_kes,
        currency_code=currency_code,
        total_amount_local=total_amount_local,
        shipping_country=country_code,
        shipping_address=payload.shipping_address.model_dump(mode="json"),
    )
    db.add(order)
    await db.flush()

    for line in resolved_lines:
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=line.product_id,
                variant_id=line.variant_id,
                quantity=line.quantity,
                unit_price_usd_at_purchase=line.retail_unit_price_usd,
                supplier_unit_cost_usd=line.supplier_unit_cost_usd,
                line_total_usd=line.retail_unit_price_usd * line.quantity,
            )
        )
    db.add(OrderStatusHistory(order_id=order.id, to_status=OrderStatus.PENDING_PAYMENT, note="Order created at checkout"))

    # Decrement stock atomically with order creation ONLY for READY_TO_SHIP items.
    # MADE_TO_ORDER items undergo custom factory production and should not mutate
    # placeholder stock counts.
    for line in resolved_lines:
        if line.variant_id is None or line.stock_type != StockType.READY_TO_SHIP:
            continue
        stock_update = await db.execute(
            update(ProductVariant)
            .where(ProductVariant.id == line.variant_id, ProductVariant.stock_qty >= line.quantity)
            .values(stock_qty=ProductVariant.stock_qty - line.quantity)
        )
        if stock_update.rowcount == 0:  # type: ignore[attr-defined]
            await db.rollback()
            raise HTTPException(
                status_code=400,
                detail="Not enough ready stock available for one of the items in your cart. Please adjust the quantity.",
            )

    # Re-check the usage limit inside the transaction to close the race where
    # two concurrent checkouts both passed the earlier "active discount"
    # lookup when only one use was left.
    if applied_discount is not None:
        discount_update = await db.execute(
            update(DiscountCode)
            .where(
                DiscountCode.id == applied_discount.id,
                (DiscountCode.usage_limit.is_(None)) | (DiscountCode.times_used < DiscountCode.usage_limit),
            )
            .values(times_used=DiscountCode.times_used + 1)
        )
        if discount_update.rowcount == 0:  # type: ignore[attr-defined]
            await db.rollback()
            raise HTTPException(
                status_code=400,
                detail=f'Discount code "{applied_discount.code}" has just reached its usage limit. Please remove it and try again.',
            )

    await log_audit(
        db,
        user_id=user_id,
        action="CREATE_ORDER",
        entity_type="Order",
        entity_id=str(order.id),
        metadata={"totalAmountUsd": str(breakdown.total_amount_usd), "paymentMethod": payload.payment_method},
    )
    await db.commit()

    payment_instructions: dict = {}

    if payload.payment_method == "MPESA":
        try:
            stk_result = await mpesa_daraja.stk_push(
                phone=payload.mpesa_phone,  # type: ignore[arg-type]
                amount_kes=total_amount_kes,
                account_reference=str(order.id),
                transaction_desc=f"Hiar Business order {order.id}",
            )
            expected_provider_amount = mpesa_daraja.expected_provider_amount_kes(total_amount_kes)
            db.add(
                Payment(
                    order_id=order.id,
                    provider=PaymentProviderType.MPESA,
                    provider_ref=stk_result.CheckoutRequestID,
                    provider_amount_kes=expected_provider_amount,
                    amount_kes=total_amount_kes,
                    currency_code=currency_code,
                    amount_local=total_amount_local,
                    status=PaymentStatus.PENDING,
                )
            )
            payment_instructions = {"message": "Check your phone to complete the M-Pesa payment."}
        except Exception as exc:  # noqa: BLE001 - M-Pesa may be unconfigured/unreachable; order still stands
            db.add(
                Payment(
                    order_id=order.id,
                    provider=PaymentProviderType.MPESA,
                    amount_kes=total_amount_kes,
                    currency_code=currency_code,
                    amount_local=total_amount_local,
                    status=PaymentStatus.FAILED,
                )
            )
            payment_instructions = {"error": f"M-Pesa is not configured yet in this environment: {exc}"}

            # Basic fraud/abuse signal: repeated failed payment initiations
            # from the same caller in a short window get flagged for review.
            if not await rate_limit(failure_rate_key, limit=3, window_seconds=1800):
                await log_audit(
                    db,
                    user_id=user_id,
                    action="FRAUD_FLAG_REPEATED_PAYMENT_FAILURES",
                    entity_type="Order",
                    entity_id=str(order.id),
                    metadata={"reason": "3+ failed M-Pesa initiations within 30 minutes"},
                )
        await db.commit()
    elif payload.payment_method == "MOBILE_MONEY":
        provider_ref = bank_transfer.initiate_bank_transfer(str(order.id)).replace("BT-", "MM-")
        db.add(
            Payment(
                order_id=order.id,
                provider=PaymentProviderType.MOBILE_MONEY,
                provider_ref=provider_ref,
                amount_kes=total_amount_kes,
                currency_code=currency_code,
                amount_local=total_amount_local,
                status=PaymentStatus.INITIATED,
            )
        )
        await db.commit()
        configured_methods = list(country_rule.payment_methods or []) if country_rule else []
        mobile_rails = [
            m
            for m in configured_methods
            if isinstance(m, dict) and (m.get("code") == "MOBILE_MONEY" or m.get("type") == "MOBILE_MONEY")
        ]
        payment_instructions = {
            "providerRef": provider_ref,
            "mobileMoneyRails": mobile_rails,
            "currencyCode": currency_code,
            "currencySymbol": currency_symbol,
            "amountLocal": str(total_amount_local),
            "amountKes": str(total_amount_kes),
        }
    else:
        provider_ref = bank_transfer.initiate_bank_transfer(str(order.id))
        db.add(
            Payment(
                order_id=order.id,
                provider=PaymentProviderType.BANK_TRANSFER,
                provider_ref=provider_ref,
                amount_kes=total_amount_kes,
                currency_code=currency_code,
                amount_local=total_amount_local,
                status=PaymentStatus.INITIATED,
            )
        )
        await db.commit()
        payment_instructions = {
            "bankDetails": bank_transfer.bank_transfer_details(),
            "amountKes": str(total_amount_kes),
            "currencyCode": currency_code,
            "currencySymbol": currency_symbol,
            "amountLocal": str(total_amount_local),
        }

    return CheckoutResponse(
        order_number=order.order_number,
        tracking_number=tracking_number,
        payment_instructions=payment_instructions,
        guest_access_token=create_guest_order_access_token(order.order_number) if is_guest else None,
        currency_code=currency_code,
        currency_symbol=currency_symbol,
        total_amount_local=total_amount_local,
    )


@router.get("", response_model=OrderListOut)
async def list_my_orders(
    page: int = Query(default=1, ge=1),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> OrderListOut:
    total = await db.scalar(
        select(func.count()).select_from(Order).where(Order.user_id == current_user.id)
    ) or 0
    orders = (
        (
            await db.execute(
                select(Order)
                .where(Order.user_id == current_user.id)
                .order_by(Order.created_at.desc())
                .offset((page - 1) * ORDER_LIST_PAGE_SIZE)
                .limit(ORDER_LIST_PAGE_SIZE)
            )
        )
        .scalars()
        .all()
    )
    return OrderListOut(
        orders=[
            OrderListItemOut(
                order_number=o.order_number,
                tracking_number=o.tracking_number,
                status=o.status,
                currency=o.currency,
                currency_code=o.currency_code,
                currency_symbol=(
                    str(COUNTRY_DEFAULTS_MAP[o.shipping_country]["currency_symbol"])
                    if o.shipping_country in COUNTRY_DEFAULTS_MAP
                    else o.currency_code
                ),
                total_amount_usd=o.total_amount_usd,
                total_amount_kes=o.total_amount_kes,
                total_amount_local=o.total_amount_local,
                shipping_country=o.shipping_country,
                created_at=o.created_at,
            )
            for o in orders
        ],
        total=total,
        page=page,
        page_size=ORDER_LIST_PAGE_SIZE,
    )


@router.get("/{order_number}", response_model=OrderOut)
async def get_order(
    order_number: str,
    guest_token: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> OrderOut:
    order = await db.scalar(
        select(Order)
        .where(Order.order_number == order_number)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product),
            selectinload(Order.items).selectinload(OrderItem.variant),
            selectinload(Order.packages),
        )
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    is_owner = current_user is not None and current_user.id == order.user_id
    is_valid_guest = guest_token is not None and verify_guest_order_access_token(guest_token, order_number)
    if not is_owner and not is_valid_guest:
        raise HTTPException(status_code=403, detail="You do not have access to this order")

    country_rule = await db.scalar(
        select(CountryShippingRule).where(CountryShippingRule.country_code == order.shipping_country)
    )
    default_cfg = COUNTRY_DEFAULTS_MAP.get(order.shipping_country)
    currency_symbol = (
        country_rule.currency_symbol
        if country_rule
        else (str(default_cfg["currency_symbol"]) if default_cfg else order.currency_code)
    )

    return OrderOut(
        id=order.id,
        order_number=order.order_number,
        tracking_number=order.tracking_number,
        status=order.status,
        currency=order.currency,
        currency_code=order.currency_code,
        currency_symbol=currency_symbol,
        subtotal_usd=order.subtotal_usd,
        shipping_fee_usd=order.shipping_fee_usd,
        handling_fee_usd=order.handling_fee_usd,
        packaging_fee_usd=order.packaging_fee_usd,
        customs_estimate_usd=order.customs_estimate_usd,
        total_amount_usd=order.total_amount_usd,
        total_amount_kes=order.total_amount_kes,
        total_amount_local=order.total_amount_local,
        cancellation_fee_usd=order.cancellation_fee_usd,
        refund_amount_usd=order.refund_amount_usd,
        shipping_country=order.shipping_country,
        shipping_address=order.shipping_address,
        items=[_order_item_to_out(item) for item in order.items],
        packages=[OrderPackageOut(package_code=p.package_code, status=p.status.value) for p in order.packages],
    )


def _order_item_to_out(item: OrderItem) -> OrderItemOut:
    # variant_label composition mirrors services/cart.py::to_cart_out_items
    # for consistency between the cart and order-detail item displays.
    variant_label = None
    if item.variant is not None:
        parts = [p for p in (item.variant.length, item.variant.color, item.variant.texture) if p]
        variant_label = " / ".join(parts) if parts else None

    return OrderItemOut(
        product_id=item.product_id,
        product_name=item.product.name,
        product_slug=item.product.slug,
        variant_id=item.variant_id,
        variant_label=variant_label,
        quantity=item.quantity,
        unit_price_usd_at_purchase=item.unit_price_usd_at_purchase,
        line_total_usd=item.line_total_usd,
    )


async def _load_authorized_order(
    db: AsyncSession,
    order_number: str,
    *,
    guest_token: str | None,
    current_user: User | None,
) -> Order:
    order = await db.scalar(
        select(Order)
        .where(Order.order_number == order_number)
        .options(selectinload(Order.payments))
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    is_owner = current_user is not None and current_user.id == order.user_id
    is_valid_guest = guest_token is not None and verify_guest_order_access_token(guest_token, order_number)
    if not is_owner and not is_valid_guest:
        raise HTTPException(status_code=403, detail="You do not have access to this order")
    return order


@router.get("/{order_number}/payment-status", response_model=PaymentStatusOut)
async def get_order_payment_status(
    order_number: str,
    guest_token: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> PaymentStatusOut:
    order = await _load_authorized_order(db, order_number, guest_token=guest_token, current_user=current_user)
    latest_payment = max(order.payments, key=lambda p: p.created_at) if order.payments else None
    return PaymentStatusOut(
        order_number=order.order_number,
        order_status=order.status,
        payment_status=latest_payment.status.value if latest_payment else None,
        provider=latest_payment.provider.value if latest_payment else None,
        provider_ref=latest_payment.provider_ref if latest_payment else None,
        amount_kes=latest_payment.amount_kes if latest_payment else order.total_amount_kes,
        currency_code=latest_payment.currency_code if latest_payment else order.currency_code,
        amount_local=latest_payment.amount_local if latest_payment else order.total_amount_local,
        proof_of_payment_url=latest_payment.proof_of_payment_url if latest_payment else None,
    )


@router.post("/{order_number}/payment-proof", response_model=PaymentProofOut)
async def upload_payment_proof(
    order_number: str,
    guest_token: str | None = Query(default=None),
    reference: str | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> PaymentProofOut:
    order = await _load_authorized_order(db, order_number, guest_token=guest_token, current_user=current_user)
    manual_payments = [
        p
        for p in order.payments
        if p.provider in {PaymentProviderType.BANK_TRANSFER, PaymentProviderType.MOBILE_MONEY}
    ]
    if not manual_payments:
        raise HTTPException(status_code=400, detail="No manual transfer or mobile money payment record found for this order.")
    payment = max(manual_payments, key=lambda p: p.created_at)

    cleaned_ref = reference.strip() if reference and reference.strip() else None
    if file is None and cleaned_ref is None:
        raise HTTPException(status_code=400, detail="Provide a bank reference number or upload a payment receipt image.")

    if file is not None:
        file_bytes = await file.read()
        if not file_bytes:
            raise HTTPException(status_code=400, detail="Empty file")
        try:
            url, _ = upload_image(
                file_bytes,
                folder="hiar-business/payment-proofs",
            )
        except InvalidImageError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        payment.proof_of_payment_url = url

    if cleaned_ref is not None:
        payment.provider_ref = cleaned_ref
    if payment.status == PaymentStatus.INITIATED:
        payment.status = PaymentStatus.PENDING

    await log_audit(
        db,
        user_id=current_user.id if current_user else order.user_id,
        action="UPLOAD_PAYMENT_PROOF",
        entity_type="Payment",
        entity_id=str(payment.id),
        metadata={"orderNumber": order.order_number, "hasProofUrl": bool(payment.proof_of_payment_url)},
    )
    await db.commit()
    return PaymentProofOut(
        order_number=order.order_number,
        payment_status=payment.status.value,
        provider_ref=payment.provider_ref,
        proof_of_payment_url=payment.proof_of_payment_url,
    )


@router.post("/{order_number}/cancel", response_model=OrderOut)
async def cancel_order(
    order_number: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> OrderOut:
    order = await db.scalar(
        select(Order).where(Order.order_number == order_number).options(selectinload(Order.packages))
    )
    # 404 (not 403) whether the order doesn't exist or belongs to someone
    # else - same non-leaking convention used by the supplier routers.
    if order is None or order.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Order not found")
    if any(pkg.status != PackageStatus.EXPECTED for pkg in order.packages):
        raise HTTPException(
            status_code=400,
            detail="Packages have already arrived at our warehouse; please contact support or submit a return after delivery.",
        )

    try:
        await order_state_machine.transition_order_status(
            db, order.id, OrderStatus.CANCELLED, actor_user_id=current_user.id, note="Cancelled by customer"
        )
    except order_state_machine.InvalidTransitionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return await get_order(order_number, guest_token=None, db=db, current_user=current_user)
