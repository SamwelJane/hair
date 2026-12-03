"""Pan-African corridor definitions and idempotent country/FX seeding."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.pricing import CountryShippingRule, ExchangeRate

COUNTRY_DEFAULTS: list[dict[str, Any]] = [
    {
        "country_code": "KE",
        "country_name": "Kenya",
        "flag_code": "KE",
        "currency_code": "KES",
        "currency_symbol": "KES",
        "decimal_places": 0,
        "default_locale": "en",
        "base_fee_usd": Decimal("0.00"),
        "per_kg_fee_usd": Decimal("60.00"),
        "customs_rate_pct": Decimal("0.00"),
        "fx_spread_pct": Decimal("3.00"),
        "estimated_days_min": 5,
        "estimated_days_max": 8,
        "local_hub_name": "Nairobi Collection Hub",
        "local_hub_address": "Cherubim Express Desk, Nairobi CBD, Kenya",
        "local_support_whatsapp": "+254712197226",
        "default_fx_rate": Decimal("130.0000"),
        "payment_methods": [
            {
                "code": "MPESA",
                "label": "M-Pesa STK Push",
                "label_fr": "M-Pesa STK Push",
                "label_vi": "M-Pesa STK Push",
                "instructions": "Enter your M-Pesa number at checkout and approve the payment prompt on your phone.",
            },
            {
                "code": "BANK_TRANSFER",
                "label": "Equity Bank Paybill (247247)",
                "label_fr": "Virement Equity Paybill (247247)",
                "label_vi": "Chuyển khoản Equity (247247)",
                "instructions": "Paybill 247247 · Account 0310173604563 · Cherubim Express Ltd",
            },
        ],
    },
    {
        "country_code": "CM",
        "country_name": "Cameroon",
        "flag_code": "CM",
        "currency_code": "XAF",
        "currency_symbol": "FCFA",
        "decimal_places": 0,
        "default_locale": "fr",
        "base_fee_usd": Decimal("5.00"),
        "per_kg_fee_usd": Decimal("65.00"),
        "customs_rate_pct": Decimal("5.00"),
        "fx_spread_pct": Decimal("3.00"),
        "estimated_days_min": 6,
        "estimated_days_max": 10,
        "local_hub_name": "Douala / Yaoundé Agency",
        "local_hub_address": "Akwa Express Counter, Douala, Cameroon",
        "local_support_whatsapp": "+237600000001",
        "default_fx_rate": Decimal("610.0000"),
        "payment_methods": [
            {
                "code": "MOBILE_MONEY",
                "label": "MTN MoMo / Orange Money Cameroon",
                "label_fr": "MTN MoMo / Orange Money Cameroun",
                "label_vi": "MTN MoMo / Orange Money Cameroon",
                "instructions": "Transfer total FCFA to Cameroon Merchant Desk and upload your transaction ID/receipt.",
            },
            {
                "code": "BANK_TRANSFER",
                "label": "Local Bank Transfer / Agency Deposit",
                "label_fr": "Virement Bancaire / Dépôt Agence Douala",
                "label_vi": "Chuyển khoản ngân hàng Cameroon",
                "instructions": "Submit bank transfer slip or Douala counter receipt with your ORD-CM order number.",
            },
        ],
    },
    {
        "country_code": "GH",
        "country_name": "Ghana",
        "flag_code": "GH",
        "currency_code": "GHS",
        "currency_symbol": "GH₵",
        "decimal_places": 2,
        "default_locale": "en",
        "base_fee_usd": Decimal("5.00"),
        "per_kg_fee_usd": Decimal("64.00"),
        "customs_rate_pct": Decimal("5.00"),
        "fx_spread_pct": Decimal("3.00"),
        "estimated_days_min": 6,
        "estimated_days_max": 10,
        "local_hub_name": "Accra Collection Hub",
        "local_hub_address": "Osu Ringway Pickup Office, Accra, Ghana",
        "local_support_whatsapp": "+233200000001",
        "default_fx_rate": Decimal("15.8000"),
        "payment_methods": [
            {
                "code": "MOBILE_MONEY",
                "label": "MTN MoMo / Telecel Cash Ghana",
                "label_fr": "MTN MoMo / Telecel Cash Ghana",
                "label_vi": "MTN MoMo / Telecel Cash Ghana",
                "instructions": "Send GHS total to Ghana Merchant MoMo wallet and submit your transaction reference.",
            },
            {
                "code": "BANK_TRANSFER",
                "label": "Ghana Bank Transfer",
                "label_fr": "Virement Bancaire Ghana",
                "label_vi": "Chuyển khoản ngân hàng Ghana",
                "instructions": "Reference your ORD-GH order number and upload payment proof for verification.",
            },
        ],
    },
    {
        "country_code": "CI",
        "country_name": "Ivory Coast",
        "flag_code": "CI",
        "currency_code": "XOF",
        "currency_symbol": "CFA",
        "decimal_places": 0,
        "default_locale": "fr",
        "base_fee_usd": Decimal("5.00"),
        "per_kg_fee_usd": Decimal("65.00"),
        "customs_rate_pct": Decimal("5.00"),
        "fx_spread_pct": Decimal("3.00"),
        "estimated_days_min": 6,
        "estimated_days_max": 10,
        "local_hub_name": "Abidjan Plateau Hub",
        "local_hub_address": "Plateau Commerce Counter, Abidjan, Côte d'Ivoire",
        "local_support_whatsapp": "+2250700000001",
        "default_fx_rate": Decimal("610.0000"),
        "payment_methods": [
            {
                "code": "MOBILE_MONEY",
                "label": "Wave / Orange Money / MTN Côte d'Ivoire",
                "label_fr": "Wave / Orange Money / MTN Côte d'Ivoire",
                "label_vi": "Wave / Orange Money Bờ Biển Ngà",
                "instructions": "Pay via Wave or Orange Money CI and upload your payment screenshot/reference.",
            },
            {
                "code": "BANK_TRANSFER",
                "label": "Bank Transfer (Ivory Coast)",
                "label_fr": "Virement Bancaire Abidjan",
                "label_vi": "Chuyển khoản ngân hàng Abidjan",
                "instructions": "Include ORD-CI reference and upload bank transfer receipt.",
            },
        ],
    },
    {
        "country_code": "GN",
        "country_name": "Guinea",
        "flag_code": "GN",
        "currency_code": "GNF",
        "currency_symbol": "GNF",
        "decimal_places": 0,
        "default_locale": "fr",
        "base_fee_usd": Decimal("6.00"),
        "per_kg_fee_usd": Decimal("68.00"),
        "customs_rate_pct": Decimal("5.00"),
        "fx_spread_pct": Decimal("3.00"),
        "estimated_days_min": 7,
        "estimated_days_max": 12,
        "local_hub_name": "Conakry Pickup Desk",
        "local_hub_address": "Kaloum Express Hub, Conakry, Guinea",
        "local_support_whatsapp": "+224620000001",
        "default_fx_rate": Decimal("8600.0000"),
        "payment_methods": [
            {
                "code": "MOBILE_MONEY",
                "label": "Orange Money / MTN Guinea",
                "label_fr": "Orange Money / MTN Guinée",
                "label_vi": "Orange Money / MTN Guinea",
                "instructions": "Send GNF amount to Conakry Merchant desk and submit confirmation reference.",
            },
            {
                "code": "BANK_TRANSFER",
                "label": "Conakry Bank / Desk Deposit",
                "label_fr": "Virement / Dépôt Agence Conakry",
                "label_vi": "Chuyển khoản ngân hàng Conakry",
                "instructions": "Quote ORD-GN reference and upload deposit slip.",
            },
        ],
    },
    {
        "country_code": "SN",
        "country_name": "Senegal",
        "flag_code": "SN",
        "currency_code": "XOF",
        "currency_symbol": "CFA",
        "decimal_places": 0,
        "default_locale": "fr",
        "base_fee_usd": Decimal("5.00"),
        "per_kg_fee_usd": Decimal("65.00"),
        "customs_rate_pct": Decimal("5.00"),
        "fx_spread_pct": Decimal("3.00"),
        "estimated_days_min": 6,
        "estimated_days_max": 10,
        "local_hub_name": "Dakar Collection Hub",
        "local_hub_address": "Plateau Air-Freight Desk, Dakar, Senegal",
        "local_support_whatsapp": "+221770000001",
        "default_fx_rate": Decimal("610.0000"),
        "payment_methods": [
            {
                "code": "MOBILE_MONEY",
                "label": "Wave / Orange Money Senegal",
                "label_fr": "Wave / Orange Money Sénégal",
                "label_vi": "Wave / Orange Money Senegal",
                "instructions": "Pay via Wave or Orange Money Senegal and attach transaction reference.",
            },
            {
                "code": "BANK_TRANSFER",
                "label": "Bank Transfer Senegal",
                "label_fr": "Virement Bancaire Dakar",
                "label_vi": "Chuyển khoản ngân hàng Dakar",
                "instructions": "Quote ORD-SN reference and attach transfer proof.",
            },
        ],
    },
    {
        "country_code": "ZA",
        "country_name": "South Africa",
        "flag_code": "ZA",
        "currency_code": "ZAR",
        "currency_symbol": "R",
        "decimal_places": 2,
        "default_locale": "en",
        "base_fee_usd": Decimal("5.00"),
        "per_kg_fee_usd": Decimal("62.00"),
        "customs_rate_pct": Decimal("6.00"),
        "fx_spread_pct": Decimal("3.00"),
        "estimated_days_min": 6,
        "estimated_days_max": 9,
        "local_hub_name": "Johannesburg Hub",
        "local_hub_address": "Sandton / OR Tambo Clearance Desk, Johannesburg, South Africa",
        "local_support_whatsapp": "+27820000001",
        "default_fx_rate": Decimal("18.2000"),
        "payment_methods": [
            {
                "code": "BANK_TRANSFER",
                "label": "Instant EFT / Bank Transfer (ZAR)",
                "label_fr": "Virement EFT Afrique du Sud (ZAR)",
                "label_vi": "Chuyển khoản EFT Nam Phi (ZAR)",
                "instructions": "Transfer exact ZAR total referencing your ORD-ZA order number and upload POP.",
            },
        ],
    },
    {
        "country_code": "GA",
        "country_name": "Gabon",
        "flag_code": "GA",
        "currency_code": "XAF",
        "currency_symbol": "FCFA",
        "decimal_places": 0,
        "default_locale": "fr",
        "base_fee_usd": Decimal("6.00"),
        "per_kg_fee_usd": Decimal("67.00"),
        "customs_rate_pct": Decimal("5.00"),
        "fx_spread_pct": Decimal("3.00"),
        "estimated_days_min": 7,
        "estimated_days_max": 11,
        "local_hub_name": "Libreville Pickup Hub",
        "local_hub_address": "Centre-Ville Express Desk, Libreville, Gabon",
        "local_support_whatsapp": "+24107000001",
        "default_fx_rate": Decimal("610.0000"),
        "payment_methods": [
            {
                "code": "MOBILE_MONEY",
                "label": "Airtel Money / Moov Money Gabon",
                "label_fr": "Airtel Money / Moov Money Gabon",
                "label_vi": "Airtel Money / Moov Money Gabon",
                "instructions": "Send FCFA total to Libreville Merchant Wallet and upload your confirmation code.",
            },
            {
                "code": "BANK_TRANSFER",
                "label": "Gabon Bank Transfer",
                "label_fr": "Virement Bancaire Libreville",
                "label_vi": "Chuyển khoản ngân hàng Libreville",
                "instructions": "Quote ORD-GA reference and upload receipt.",
            },
        ],
    },
    {
        "country_code": "CG",
        "country_name": "Congo Brazzaville",
        "flag_code": "CG",
        "currency_code": "XAF",
        "currency_symbol": "FCFA",
        "decimal_places": 0,
        "default_locale": "fr",
        "base_fee_usd": Decimal("6.00"),
        "per_kg_fee_usd": Decimal("68.00"),
        "customs_rate_pct": Decimal("5.00"),
        "fx_spread_pct": Decimal("3.00"),
        "estimated_days_min": 7,
        "estimated_days_max": 11,
        "local_hub_name": "Brazzaville Collection Hub",
        "local_hub_address": "Poto-Poto Express Counter, Brazzaville, Republic of the Congo",
        "local_support_whatsapp": "+242060000001",
        "default_fx_rate": Decimal("610.0000"),
        "payment_methods": [
            {
                "code": "MOBILE_MONEY",
                "label": "MTN MoMo / Airtel Money Brazzaville",
                "label_fr": "MTN MoMo / Airtel Money Brazzaville",
                "label_vi": "MTN MoMo / Airtel Money Brazzaville",
                "instructions": "Pay via MTN MoMo or Airtel Money CG and enter transaction reference.",
            },
            {
                "code": "BANK_TRANSFER",
                "label": "Bank Transfer / Brazzaville Desk",
                "label_fr": "Virement / Dépôt Agence Brazzaville",
                "label_vi": "Chuyển khoản / Nộp quầy Brazzaville",
                "instructions": "Quote ORD-CG order number and upload payment slip.",
            },
        ],
    },
    {
        "country_code": "CD",
        "country_name": "Congo Kinshasa",
        "flag_code": "CD",
        "currency_code": "USD",
        "currency_symbol": "USD",
        "decimal_places": 2,
        "default_locale": "fr",
        "base_fee_usd": Decimal("6.00"),
        "per_kg_fee_usd": Decimal("68.00"),
        "customs_rate_pct": Decimal("5.00"),
        "fx_spread_pct": Decimal("2.00"),
        "estimated_days_min": 7,
        "estimated_days_max": 12,
        "local_hub_name": "Kinshasa Gombe Hub",
        "local_hub_address": "Gombe Air Freight Counter, Kinshasa, DR Congo",
        "local_support_whatsapp": "+243810000001",
        "default_fx_rate": Decimal("1.0000"),
        "payment_methods": [
            {
                "code": "MOBILE_MONEY",
                "label": "M-Pesa DRC / Airtel Money / Orange Money Kinshasa",
                "label_fr": "M-Pesa RDC / Airtel Money / Orange Money Kinshasa",
                "label_vi": "M-Pesa / Airtel / Orange Money Kinshasa",
                "instructions": "Send USD or CDF equivalent via M-Pesa RDC / Airtel Money and upload transaction ref.",
            },
            {
                "code": "BANK_TRANSFER",
                "label": "Rawbank / Equity BCDC USD Transfer",
                "label_fr": "Virement USD Rawbank / Equity BCDC",
                "label_vi": "Chuyển khoản USD Kinshasa",
                "instructions": "Quote ORD-CD order number and upload transfer receipt.",
            },
        ],
    },
]

DEFAULT_FX_BY_CURRENCY: dict[str, Decimal] = {
    "USD": Decimal("1.0000"),
    "KES": Decimal("130.0000"),
    "XAF": Decimal("610.0000"),
    "XOF": Decimal("610.0000"),
    "GHS": Decimal("15.8000"),
    "GNF": Decimal("8600.0000"),
    "ZAR": Decimal("18.2000"),
    "CDF": Decimal("2850.0000"),
}

COUNTRY_DEFAULTS_MAP: dict[str, dict[str, Any]] = {
    str(entry["country_code"]): entry for entry in COUNTRY_DEFAULTS
}


class MarketNotReadyError(Exception):
    pass


async def get_checkout_country_rule(db: AsyncSession, country_code: str) -> CountryShippingRule:
    code = country_code.strip().upper()
    rule = await db.scalar(select(CountryShippingRule).where(CountryShippingRule.country_code == code))
    if rule is None:
        raise MarketNotReadyError(f"No shipping rule configured for country {code}")
    if not rule.is_active or not rule.is_market_ready:
        raise MarketNotReadyError(f"Checkout is not available for {code} yet.")
    return rule


async def ensure_country_seed_data(db: AsyncSession, admin_user_id: uuid.UUID | None = None) -> None:
    """Idempotently creates or updates all 10 African launch corridor rules & FX rows."""
    for entry in COUNTRY_DEFAULTS:
        rule = await db.scalar(
            select(CountryShippingRule).where(CountryShippingRule.country_code == entry["country_code"])
        )
        if rule is None:
            rule = CountryShippingRule(
                country_code=entry["country_code"],
                country_name=entry["country_name"],
                flag_code=entry["flag_code"],
                currency_code=entry["currency_code"],
                currency_symbol=entry["currency_symbol"],
                decimal_places=entry["decimal_places"],
                default_locale=entry["default_locale"],
                is_active=True,
                is_market_ready=False,
                base_fee_usd=entry["base_fee_usd"],
                per_kg_fee_usd=entry["per_kg_fee_usd"],
                customs_rate_pct=entry["customs_rate_pct"],
                fx_spread_pct=entry["fx_spread_pct"],
                estimated_days_min=entry["estimated_days_min"],
                estimated_days_max=entry["estimated_days_max"],
                local_hub_name=entry["local_hub_name"],
                local_hub_address=entry["local_hub_address"],
                local_support_whatsapp=entry["local_support_whatsapp"],
                payment_methods=entry["payment_methods"],
            )
            db.add(rule)
        else:
            # Backfill newly added metadata on pre-existing KE row while keeping admin custom rates
            rule.flag_code = rule.flag_code or entry["flag_code"]
            if rule.country_code == "KE" and rule.currency_code == "KES":
                rule.currency_symbol = entry["currency_symbol"]
                rule.payment_methods = rule.payment_methods or entry["payment_methods"]
                rule.local_hub_name = rule.local_hub_name or entry["local_hub_name"]
                rule.local_hub_address = rule.local_hub_address or entry["local_hub_address"]
                rule.local_support_whatsapp = rule.local_support_whatsapp or entry["local_support_whatsapp"]

    if admin_user_id is not None:
        for currency_code, fx_rate in DEFAULT_FX_BY_CURRENCY.items():
            if currency_code == "USD":
                continue
            existing_fx = await db.scalar(
                select(ExchangeRate).where(
                    ExchangeRate.base_currency == "USD",
                    ExchangeRate.target_currency == currency_code,
                )
            )
            if existing_fx is None:
                db.add(
                    ExchangeRate(
                        base_currency="USD",
                        target_currency=currency_code,
                        rate=fx_rate,
                        updated_by_id=admin_user_id,
                    )
                )

    await db.flush()
