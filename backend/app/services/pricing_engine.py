from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


def _round2(value: Decimal) -> Decimal:
    """Matches the old app's Math.round(value * 100) / 100 - round-half-up,
    not banker's rounding, so money always rounds the same way a customer
    would expect (and the same way the JS engine did)."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_retail_price(supplier_price_usd: Decimal, margin_pct: Decimal) -> Decimal:
    """Applies platform/supplier markup to a base supplier cost."""
    if not margin_pct:
        return _round2(supplier_price_usd)
    return _round2(supplier_price_usd * (Decimal(1) + (margin_pct / Decimal(100))))


@dataclass
class PriceLineItem:
    unit_price_usd: Decimal
    quantity: int
    # Per-line markup %, driven by that line's supplier margin. Falls back to
    # the top-level commission_pct (or 0 when unset) when None.
    margin_pct: Decimal | None = None
    # Active DEAL placement retail unit price (already includes any margin).
    deal_unit_price_usd: Decimal | None = None
    customs_duty_rate_pct: Decimal | None = None
    import_vat_rate_pct: Decimal = Decimal(0)
    other_levy_rate_pct: Decimal = Decimal(0)


@dataclass
class ShippingRuleInput:
    base_fee_usd: Decimal
    per_kg_fee_usd: Decimal
    customs_rate_pct: Decimal


@dataclass
class DiscountCodeInput:
    type: str  # "percent" | "fixed"
    value: Decimal
    min_order_usd: Decimal | None = None


@dataclass
class PriceBreakdown:
    subtotal_usd: Decimal
    shipping_fee_usd: Decimal
    handling_fee_usd: Decimal
    customs_estimate_usd: Decimal
    discount_usd: Decimal
    total_amount_usd: Decimal
    total_weight_grams: int
    supplier_subtotal_usd: Decimal = Decimal(0)
    platform_margin_usd: Decimal = Decimal(0)
    packaging_fee_usd: Decimal = Decimal(0)
    customs_duty_estimate_usd: Decimal = Decimal(0)
    import_vat_estimate_usd: Decimal = Decimal(0)
    other_levy_estimate_usd: Decimal = Decimal(0)


@dataclass
class CalculatePriceInput:
    items: list[PriceLineItem]
    total_weight_grams: int
    shipping_rule: ShippingRuleInput | None = None
    handling_fee_usd: Decimal = Decimal(0)
    commission_pct: Decimal | None = None
    shipping_per_kg_usd: Decimal | None = None
    packaging_fee_usd: Decimal | None = None
    discount_code: DiscountCodeInput | None = None


def calculate_price(input: CalculatePriceInput) -> PriceBreakdown:
    """Calculates transparent landed cost across product, shipping, packaging,
    customs, handling, and promo discounts so item lines sum cleanly to order
    subtotals and fees are never double-counted."""
    supplier_subtotal = _round2(sum((item.unit_price_usd * item.quantity for item in input.items), Decimal(0)))

    raw_retail_sum = Decimal(0)
    for item in input.items:
        if item.deal_unit_price_usd is not None:
            raw_retail_sum += _round2(item.deal_unit_price_usd) * item.quantity
        else:
            effective_margin = (
                item.margin_pct if item.margin_pct is not None else (input.commission_pct if input.commission_pct is not None else Decimal(0))
            )
            if effective_margin:
                raw_retail_sum += compute_retail_price(item.unit_price_usd, effective_margin) * item.quantity
            else:
                raw_retail_sum += item.unit_price_usd * item.quantity
    subtotal_usd = _round2(raw_retail_sum)

    weight_kg = Decimal(input.total_weight_grams) / Decimal(1000)
    base_fee = input.shipping_rule.base_fee_usd if input.shipping_rule is not None else Decimal(0)
    per_kg_rate = (
        input.shipping_per_kg_usd
        if input.shipping_per_kg_usd is not None
        else (input.shipping_rule.per_kg_fee_usd if input.shipping_rule is not None else Decimal(0))
    )
    shipping_fee_usd = _round2(base_fee + (per_kg_rate * weight_kg))
    packaging_fee = _round2(input.packaging_fee_usd) if input.packaging_fee_usd is not None else Decimal(0)

    duty_total = Decimal(0)
    vat_total = Decimal(0)
    levy_total = Decimal(0)
    for item in input.items:
        effective_margin = (
            item.margin_pct
            if item.margin_pct is not None
            else (input.commission_pct if input.commission_pct is not None else Decimal(0))
        )
        retail_line = (
            _round2(item.deal_unit_price_usd) * item.quantity
            if item.deal_unit_price_usd is not None
            else (
                compute_retail_price(item.unit_price_usd, effective_margin) * item.quantity
                if effective_margin
                else item.unit_price_usd * item.quantity
            )
        )
        duty_rate = (
            item.customs_duty_rate_pct
            if item.customs_duty_rate_pct is not None
            else (input.shipping_rule.customs_rate_pct if input.shipping_rule is not None else Decimal(0))
        )
        duty = _round2(retail_line * duty_rate / Decimal(100))
        vat = _round2((retail_line + duty) * item.import_vat_rate_pct / Decimal(100))
        levy = _round2(retail_line * item.other_levy_rate_pct / Decimal(100))
        duty_total += duty
        vat_total += vat
        levy_total += levy
    customs_duty_estimate_usd = _round2(duty_total)
    import_vat_estimate_usd = _round2(vat_total)
    other_levy_estimate_usd = _round2(levy_total)
    customs_estimate_usd = _round2(customs_duty_estimate_usd + import_vat_estimate_usd + other_levy_estimate_usd)
    handling_fee_usd = _round2(input.handling_fee_usd)

    discount_usd = Decimal(0)
    if input.discount_code is not None:
        min_order = input.discount_code.min_order_usd or Decimal(0)
        if subtotal_usd >= min_order:
            if input.discount_code.type == "percent":
                discount_usd = _round2(subtotal_usd * (input.discount_code.value / Decimal(100)))
            else:
                discount_usd = _round2(input.discount_code.value)

    total_amount_usd = _round2(
        max(
            Decimal(0),
            subtotal_usd + shipping_fee_usd + packaging_fee + handling_fee_usd + customs_estimate_usd - discount_usd,
        )
    )

    platform_margin_usd = _round2((subtotal_usd - supplier_subtotal) + packaging_fee + handling_fee_usd - discount_usd)

    return PriceBreakdown(
        subtotal_usd=subtotal_usd,
        shipping_fee_usd=shipping_fee_usd,
        handling_fee_usd=handling_fee_usd,
        customs_estimate_usd=customs_estimate_usd,
        discount_usd=discount_usd,
        total_amount_usd=total_amount_usd,
        total_weight_grams=input.total_weight_grams,
        supplier_subtotal_usd=supplier_subtotal,
        platform_margin_usd=platform_margin_usd,
        packaging_fee_usd=packaging_fee,
        customs_duty_estimate_usd=customs_duty_estimate_usd,
        import_vat_estimate_usd=import_vat_estimate_usd,
        other_levy_estimate_usd=other_levy_estimate_usd,
    )
