import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.catalog import Product, ProductVariant, Supplier
from app.models.enums import HomepagePlacementSection, ProductStatus, StockType
from app.models.homepage import HomepageProductPlacement
from app.models.pricing import CountryShippingRule, CountryTariffRule, DiscountCode
from app.services.pricing_engine import (
    CalculatePriceInput,
    DiscountCodeInput,
    PriceBreakdown,
    PriceLineItem,
    ShippingRuleInput,
    _round2,
    calculate_price,
    compute_retail_price,
)
from app.services.pricing_settings import find_active_discount_code, get_pricing_settings


class ShippingRuleNotFoundError(Exception):
    pass


class ProductNotFoundError(Exception):
    pass


class CartValidationError(Exception):
    pass


@dataclass
class CartLineInput:
    product_id: uuid.UUID
    quantity: int
    variant_id: uuid.UUID | None = None


@dataclass
class ResolvedCartLine:
    product_id: uuid.UUID
    quantity: int
    unit_price_usd: Decimal
    supplier_unit_cost_usd: Decimal
    retail_unit_price_usd: Decimal
    weight_grams: int
    margin_pct: Decimal
    deal_unit_price_usd: Decimal | None = None
    variant_id: uuid.UUID | None = None
    stock_type: StockType = StockType.MADE_TO_ORDER
    customs_hs_code: str | None = None
    customs_duty_rate_pct: Decimal | None = None
    import_vat_rate_pct: Decimal = Decimal(0)
    other_levy_rate_pct: Decimal = Decimal(0)


@dataclass
class CartBreakdownResult:
    breakdown: PriceBreakdown
    resolved_lines: list[ResolvedCartLine]
    applied_discount: DiscountCode | None


def effective_margin_pct(supplier: Supplier | None, default_commission_pct: Decimal) -> Decimal:
    """Uses customized supplier margin when non-zero, otherwise platform default."""
    if supplier is not None and supplier.default_margin_pct:
        return Decimal(supplier.default_margin_pct)
    return Decimal(default_commission_pct)


async def get_active_deal_prices(
    db: AsyncSession, product_ids: list[uuid.UUID]
) -> dict[uuid.UUID, Decimal]:
    if not product_ids:
        return {}
    now = datetime.now(UTC)
    rows = (
        await db.execute(
            select(HomepageProductPlacement.product_id, HomepageProductPlacement.sale_price_usd)
            .where(
                HomepageProductPlacement.product_id.in_(product_ids),
                HomepageProductPlacement.section == HomepagePlacementSection.DEAL,
                HomepageProductPlacement.is_active.is_(True),
                HomepageProductPlacement.sale_price_usd.is_not(None),
                or_(HomepageProductPlacement.starts_at.is_(None), HomepageProductPlacement.starts_at <= now),
                or_(HomepageProductPlacement.ends_at.is_(None), HomepageProductPlacement.ends_at >= now),
            )
            .order_by(HomepageProductPlacement.sort_order)
        )
    ).all()
    deals: dict[uuid.UUID, Decimal] = {}
    for product_id, sale_price_usd in rows:
        if product_id not in deals and sale_price_usd is not None:
            deals[product_id] = Decimal(sale_price_usd)
    return deals


def compute_variant_retail_pricing(
    product: Product,
    variant: ProductVariant | None,
    default_commission_pct: Decimal,
    deal_sale_price_usd: Decimal | None = None,
    quantity: int = 1,
) -> tuple[Decimal, Decimal, Decimal, Decimal | None]:
    """Returns (supplier_unit_cost, retail_unit_price, margin_pct, deal_unit_price)."""
    delta = Decimal(variant.price_delta_usd) if variant is not None else Decimal(0)
    supplier_unit_cost = _round2(Decimal(product.base_price_usd) + delta)
    margin_pct = effective_margin_pct(product.supplier, default_commission_pct)

    if deal_sale_price_usd is not None:
        retail_delta = compute_retail_price(delta, margin_pct) if delta else Decimal(0)
        retail_unit = max(Decimal("0.01"), _round2(Decimal(deal_sale_price_usd) + retail_delta))
        return supplier_unit_cost, retail_unit, margin_pct, retail_unit

    retail_unit = compute_retail_price(supplier_unit_cost, margin_pct)
    if product.wholesale_tiers:
        applicable_discounts = [
            Decimal(str(tier.get("discount_pct", 0)))
            for tier in product.wholesale_tiers
            if isinstance(tier, dict) and quantity >= int(tier.get("min_qty", 0))
        ]
        best_discount = max(applicable_discounts, default=Decimal(0))
        if best_discount > 0:
            tier_unit = _round2(retail_unit * (Decimal(1) - best_discount / Decimal(100)))
            return supplier_unit_cost, tier_unit, margin_pct, tier_unit
    return supplier_unit_cost, retail_unit, margin_pct, None


async def resolve_cart_lines(
    db: AsyncSession, items: list[CartLineInput], default_margin_pct: Decimal
) -> list[ResolvedCartLine]:
    resolved: list[ResolvedCartLine] = []
    deal_prices = await get_active_deal_prices(db, list({item.product_id for item in items}))

    for item in items:
        product = await db.get(
            Product, item.product_id, options=[selectinload(Product.supplier), selectinload(Product.variants)]
        )
        if product is None:
            raise ProductNotFoundError(f"Product {item.product_id} not found")
        if product.status != ProductStatus.PUBLISHED:
            raise CartValidationError(f"{product.name} is not currently available.")
        if product.stock_type == StockType.DISCONTINUED:
            raise CartValidationError(f"{product.name} has been discontinued.")

        variant: ProductVariant | None = None
        if item.variant_id is not None:
            variant = await db.get(ProductVariant, item.variant_id)
            if variant is None or variant.product_id != product.id:
                raise CartValidationError(f"Selected option does not belong to {product.name}.")
        elif product.variants:
            raise CartValidationError(f"Please select an option for {product.name}.")

        if item.quantity < product.moq:
            raise CartValidationError(
                f"Minimum order quantity for {product.name} is {product.moq}."
            )
        if (
            product.stock_type == StockType.READY_TO_SHIP
            and variant is not None
            and item.quantity > variant.stock_qty
        ):
            raise CartValidationError(
                f"Not enough ready stock for {product.name}. Only {variant.stock_qty} available."
            )

        supplier_cost, retail_unit, margin_pct, deal_unit = compute_variant_retail_pricing(
            product,
            variant,
            default_margin_pct,
            deal_prices.get(product.id),
            quantity=item.quantity,
        )
        weight_per_unit = (
            variant.weight_override_grams if variant and variant.weight_override_grams else product.base_weight_grams
        )

        resolved.append(
            ResolvedCartLine(
                product_id=item.product_id,
                variant_id=item.variant_id,
                quantity=item.quantity,
                unit_price_usd=retail_unit,
                supplier_unit_cost_usd=supplier_cost,
                retail_unit_price_usd=retail_unit,
                weight_grams=weight_per_unit * item.quantity,
                margin_pct=margin_pct,
                deal_unit_price_usd=deal_unit,
                stock_type=product.stock_type or StockType.MADE_TO_ORDER,
                customs_hs_code=product.customs_hs_code,
            )
        )

    return resolved


async def calculate_cart_breakdown(
    db: AsyncSession,
    items: list[CartLineInput],
    country_code: str,
    discount_code: str | None = None,
) -> CartBreakdownResult:
    settings = await get_pricing_settings(db)

    shipping_rule = await db.scalar(
        select(CountryShippingRule).where(CountryShippingRule.country_code == country_code.upper())
    )
    if shipping_rule is None:
        raise ShippingRuleNotFoundError(f"No shipping rule configured for country {country_code}")

    discount = await find_active_discount_code(db, discount_code) if discount_code else None
    resolved_lines = await resolve_cart_lines(db, items, Decimal(settings.commission_pct))

    if shipping_rule.is_market_ready:
        hs_codes = {line.customs_hs_code for line in resolved_lines if line.customs_hs_code}
        today = datetime.now(UTC).date()
        tariff_rows: list[CountryTariffRule] = []
        if hs_codes:
            tariff_result = await db.execute(
                select(CountryTariffRule)
                .where(
                    CountryTariffRule.country_code == country_code.upper(),
                    CountryTariffRule.hs_code.in_(hs_codes),
                    CountryTariffRule.valid_from <= today,
                    or_(CountryTariffRule.valid_until.is_(None), CountryTariffRule.valid_until >= today),
                )
                .order_by(CountryTariffRule.valid_from.desc())
            )
            tariff_rows = list(tariff_result.scalars().all())
        tariffs_by_hs: dict[str, CountryTariffRule] = {}
        for tariff_row in tariff_rows:
            tariffs_by_hs.setdefault(tariff_row.hs_code, tariff_row)
        for line in resolved_lines:
            selected_tariff = tariffs_by_hs.get(line.customs_hs_code or "")
            if selected_tariff is None:
                raise CartValidationError(
                    f"No current approved customs tariff is available for {line.customs_hs_code or 'this product'} in {country_code.upper()}."
                )
            line.customs_duty_rate_pct = Decimal(selected_tariff.duty_rate_pct)
            line.import_vat_rate_pct = Decimal(selected_tariff.import_vat_rate_pct)
            line.other_levy_rate_pct = Decimal(selected_tariff.other_levy_rate_pct)

    effective_per_kg = (
        Decimal(shipping_rule.per_kg_fee_usd)
        if Decimal(shipping_rule.per_kg_fee_usd) > 0
        else Decimal(settings.shipping_per_kg_usd)
    )

    breakdown = calculate_price(
        CalculatePriceInput(
            items=[
                PriceLineItem(
                    unit_price_usd=line.supplier_unit_cost_usd,
                    quantity=line.quantity,
                    margin_pct=line.margin_pct,
                    deal_unit_price_usd=line.deal_unit_price_usd,
                    customs_duty_rate_pct=line.customs_duty_rate_pct,
                    import_vat_rate_pct=line.import_vat_rate_pct,
                    other_levy_rate_pct=line.other_levy_rate_pct,
                )
                for line in resolved_lines
            ],
            total_weight_grams=sum(line.weight_grams for line in resolved_lines),
            shipping_rule=ShippingRuleInput(
                base_fee_usd=Decimal(shipping_rule.base_fee_usd),
                per_kg_fee_usd=effective_per_kg,
                customs_rate_pct=Decimal(shipping_rule.customs_rate_pct),
            ),
            shipping_per_kg_usd=effective_per_kg,
            packaging_fee_usd=Decimal(settings.packaging_fee_usd),
            commission_pct=Decimal(settings.commission_pct),
            discount_code=(
                DiscountCodeInput(
                    type=discount.type,
                    value=Decimal(discount.value),
                    min_order_usd=Decimal(discount.min_order_usd) if discount.min_order_usd is not None else None,
                )
                if discount is not None
                else None
            ),
        )
    )

    return CartBreakdownResult(breakdown=breakdown, resolved_lines=resolved_lines, applied_discount=discount)
