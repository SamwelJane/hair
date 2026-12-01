#!/usr/bin/env python
"""Seed Script — Vietnamese Hair & Beauty Catalog

Idempotent database seed for local development and POC walkthroughs:
  • System role users (Admin, Vietnam Warehouse, Kenya Ops, Nairobi Buyer)
  • 4 authentic Vietnamese hair factories (Supplier rows + logins)
  • HairLength & HairColor taxonomy reference tables
  • 14 products across 4 categories (Wigs, Extensions, Bulk Hair, Hair Care)
  • Verified HD images, rich hair manufacturing specs, wholesale B2B tiers
  • Featured Categories, active Homepage Banners, Featured & Flash Deal placements

Run from the backend/ directory:
    python -m scripts.seed_poc_hair_catalog
"""

from __future__ import annotations

import asyncio
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.models.catalog import (
    Category,
    HairColor,
    HairLength,
    Product,
    ProductImage,
    ProductVariant,
    Supplier,
)
from app.models.enums import (
    CapSize,
    DrawnType,
    HairCategory,
    HairGrade,
    HomepagePlacementSection,
    LaceSize,
    LaceType,
    ProductStatus,
    PromotionSlot,
    PromotionStatus,
    StockType,
    TextureCategory,
    UserRole,
    WeftType,
    WigConstruction,
)
from app.models.homepage import HomepageBanner, HomepageProductPlacement
from app.models.identity import User
from app.models.pricing import PricingSetting
from app.models.promotions import SupplierPromotionRequest
from app.services.country_catalog import ensure_country_seed_data
from app.services.product_taxonomy import (
    STANDARD_HAIR_COLORS,
    STANDARD_HAIR_LENGTHS,
    parse_length_inches,
)

settings = get_settings()

_BROKEN_IMAGE_REPLACEMENTS: dict[str, str] = {
    "https://images.unsplash.com/photo-1520811723001-cb1e31bfef92?w=800": "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
    "https://images.unsplash.com/photo-1605980625600-ad4b23f3fd0a?w=800": "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=800",
    "https://images.unsplash.com/photo-1629136396823-e2eb8ece44e0?w=800": "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
}

SUPPLIERS = [
    {
        "name": "Hanoi Luxe Hair Co.",
        "country": "VN",
        "email": "orders@hanoiluxehair.vn",
        "whatsapp_number": "+84912345601",
        "default_margin_pct": Decimal("15.00"),
    },
    {
        "name": "Saigon Silk Tresses",
        "country": "VN",
        "email": "supply@saigonsilk.vn",
        "whatsapp_number": "+84912345602",
        "default_margin_pct": Decimal("15.00"),
    },
    {
        "name": "Mekong Delta Hair Factory",
        "country": "VN",
        "email": "export@mekongdeltahair.vn",
        "whatsapp_number": "+84912345603",
        "default_margin_pct": Decimal("15.00"),
    },
    {
        "name": "Vietnam Beauty Wholesale",
        "country": "VN",
        "email": "sales@vnbeautywholesale.vn",
        "whatsapp_number": "+84912345604",
        "default_margin_pct": Decimal("15.00"),
    },
]

CATEGORIES_META = {
    "Wigs": {
        "image_url": "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=800",
        "sort_order": 1,
    },
    "Extensions": {
        "image_url": "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=800",
        "sort_order": 2,
    },
    "Bulk Hair": {
        "image_url": "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
        "sort_order": 3,
    },
    "Hair Care": {
        "image_url": "https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=800",
        "sort_order": 4,
    },
}

PRODUCTS = [
    {
        "supplier_idx": 0,
        "category": "Wigs",
        "name": "HD Lace Front Wig — Bone Straight",
        "slug": "hd-lace-front-wig-straight",
        "description": (
            "13×4 Swiss HD lace front wig crafted from 100% Vietnamese raw cuticle-aligned hair. "
            "Pre-plucked hairline, lightly bleached knots, and adjustable glueless elastic band."
        ),
        "base_price_usd": Decimal("120.00"),
        "min_price_usd": Decimal("95.00"),
        "max_price_usd": Decimal("160.00"),
        "base_weight_grams": 280,
        "processing_time_days": 10,
        "stock_type": StockType.MADE_TO_ORDER,
        "hair_category": HairCategory.WIG,
        "hair_grade": HairGrade.RAW_SINGLE_DONOR,
        "wig_construction": WigConstruction.LACE_FRONT,
        "texture_category": TextureCategory.STRAIGHT,
        "texture_pattern": "Bone Straight",
        "drawn_type": DrawnType.DOUBLE_DRAWN,
        "lace_type": LaceType.HD_LACE,
        "lace_size": LaceSize.THIRTEEN_BY_FOUR,
        "cap_size": CapSize.MEDIUM,
        "parting_style": "Free Part",
        "pre_plucked": True,
        "bleached_knots": True,
        "baby_hair": True,
        "glueless_elastic_band": True,
        "moq": 1,
        "wholesale_tiers": [
            {"min_qty": 3, "discount_pct": 8},
            {"min_qty": 10, "discount_pct": 14},
        ],
        "variants": [
            {"length": "16 inch", "density": "150%", "color": "1B Natural Black", "price_delta": Decimal(0), "weight_override_grams": 260, "stock_qty": 0},
            {"length": "20 inch", "density": "150%", "color": "1B Natural Black", "price_delta": Decimal("20.00"), "weight_override_grams": 310, "stock_qty": 0},
            {"length": "24 inch", "density": "180%", "color": "1B Natural Black", "price_delta": Decimal("45.00"), "weight_override_grams": 380, "stock_qty": 0},
            {"length": "20 inch", "density": "180%", "color": "#27 Honey Blonde", "price_delta": Decimal("38.00"), "weight_override_grams": 330, "stock_qty": 0},
        ],
        "images": [
            "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=800",
            "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=800",
            "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
        ],
    },
    {
        "supplier_idx": 0,
        "category": "Wigs",
        "name": "Full Lace Wig — Body Wave",
        "slug": "full-lace-wig-body-wave",
        "description": (
            "Full 360-degree hand-tied lace construction allows high ponytails and free parting anywhere. "
            "Body wave steam-styled 100% single-donor Vietnamese hair."
        ),
        "base_price_usd": Decimal("150.00"),
        "min_price_usd": Decimal("130.00"),
        "max_price_usd": Decimal("200.00"),
        "base_weight_grams": 300,
        "processing_time_days": 12,
        "stock_type": StockType.MADE_TO_ORDER,
        "hair_category": HairCategory.WIG,
        "hair_grade": HairGrade.RAW_SINGLE_DONOR,
        "wig_construction": WigConstruction.FULL_LACE,
        "texture_category": TextureCategory.WAVY,
        "texture_pattern": "Body Wave",
        "drawn_type": DrawnType.SUPER_DOUBLE_DRAWN,
        "lace_type": LaceType.HD_LACE,
        "lace_size": LaceSize.FULL_LACE,
        "cap_size": CapSize.ADJUSTABLE,
        "parting_style": "Free Part",
        "pre_plucked": True,
        "bleached_knots": True,
        "baby_hair": True,
        "glueless_elastic_band": True,
        "moq": 1,
        "wholesale_tiers": [
            {"min_qty": 3, "discount_pct": 7},
            {"min_qty": 8, "discount_pct": 12},
        ],
        "variants": [
            {"length": "18 inch", "density": "150%", "color": "1B Natural Black", "price_delta": Decimal(0), "weight_override_grams": 280, "stock_qty": 0},
            {"length": "22 inch", "density": "180%", "color": "1B Natural Black", "price_delta": Decimal("35.00"), "weight_override_grams": 340, "stock_qty": 0},
            {"length": "26 inch", "density": "200%", "color": "1B Natural Black", "price_delta": Decimal("70.00"), "weight_override_grams": 420, "stock_qty": 0},
        ],
        "images": [
            "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=800",
            "https://images.unsplash.com/photo-1631729371254-42c2892f0e6e?w=800",
            "https://images.unsplash.com/photo-1595959183082-7b570b7e08e2?w=800",
        ],
    },
    {
        "supplier_idx": 1,
        "category": "Wigs",
        "name": "Glueless Closure Wig — Burmese Curly",
        "slug": "glueless-closure-wig-curly",
        "description": (
            "5×5 wear-and-go HD closure wig with bouncy Burmese curl pattern. No glue needed — "
            "piano keys elastic strap and salon comb clips keep your install secure all day."
        ),
        "base_price_usd": Decimal("100.00"),
        "min_price_usd": Decimal("85.00"),
        "max_price_usd": Decimal("140.00"),
        "base_weight_grams": 250,
        "processing_time_days": 10,
        "stock_type": StockType.MADE_TO_ORDER,
        "hair_category": HairCategory.WIG,
        "hair_grade": HairGrade.VIRGIN_UNPROCESSED,
        "wig_construction": WigConstruction.GLUELESS,
        "texture_category": TextureCategory.CURLY,
        "texture_pattern": "Burmese Curly",
        "drawn_type": DrawnType.DOUBLE_DRAWN,
        "lace_type": LaceType.TRANSPARENT_LACE,
        "lace_size": LaceSize.FIVE_BY_FIVE,
        "cap_size": CapSize.MEDIUM,
        "parting_style": "Free Part",
        "pre_plucked": True,
        "bleached_knots": False,
        "baby_hair": True,
        "glueless_elastic_band": True,
        "variants": [
            {"length": "14 inch", "density": "150%", "color": "Natural Black", "price_delta": Decimal(0), "weight_override_grams": 230, "stock_qty": 0},
            {"length": "18 inch", "density": "150%", "color": "Natural Black", "price_delta": Decimal("20.00"), "weight_override_grams": 270, "stock_qty": 0},
            {"length": "22 inch", "density": "180%", "color": "T1B/30 Auburn Ombre", "price_delta": Decimal("38.00"), "weight_override_grams": 320, "stock_qty": 0},
        ],
        "images": [
            "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
            "https://images.unsplash.com/photo-1595959183082-7b570b7e08e2?w=800",
        ],
    },
    {
        "supplier_idx": 1,
        "category": "Wigs",
        "name": "U-Part Wig — Natural Straight Silky",
        "slug": "u-part-wig-straight-silky",
        "description": (
            "Quick leave-out U-part design blends seamlessly with relaxed or pressed edges. "
            "Machine double-wefted cap in 100% Vietnamese Remy silky straight finish."
        ),
        "base_price_usd": Decimal("85.00"),
        "min_price_usd": Decimal("70.00"),
        "max_price_usd": Decimal("115.00"),
        "base_weight_grams": 220,
        "processing_time_days": 7,
        "stock_type": StockType.MADE_TO_ORDER,
        "hair_category": HairCategory.WIG,
        "hair_grade": HairGrade.REMY_STEAM_PROCESSED,
        "wig_construction": WigConstruction.U_PART,
        "texture_category": TextureCategory.STRAIGHT,
        "texture_pattern": "Natural Straight",
        "drawn_type": DrawnType.DOUBLE_DRAWN,
        "lace_type": LaceType.NONE,
        "lace_size": LaceSize.NONE,
        "cap_size": CapSize.ADJUSTABLE,
        "weft_type": WeftType.DOUBLE_MACHINE,
        "glueless_elastic_band": True,
        "variants": [
            {"length": "16 inch", "density": "150%", "color": "Natural Black", "price_delta": Decimal(0), "weight_override_grams": 200, "stock_qty": 0},
            {"length": "20 inch", "density": "150%", "color": "Natural Black", "price_delta": Decimal("18.00"), "weight_override_grams": 245, "stock_qty": 0},
            {"length": "24 inch", "density": "180%", "color": "Natural Black", "price_delta": Decimal("40.00"), "weight_override_grams": 300, "stock_qty": 0},
        ],
        "images": [
            "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=800",
            "https://images.unsplash.com/photo-1631729371254-42c2892f0e6e?w=800",
        ],
    },
    {
        "supplier_idx": 2,
        "category": "Extensions",
        "name": "Clip-In Hair Extensions — Silky Straight (7 pcs)",
        "slug": "clip-in-extensions-straight",
        "description": (
            "7-piece 120g full-head clip-in set. Double-drawn Vietnamese donor hair with "
            "silicone-lined pressure clips that protect your natural hair."
        ),
        "base_price_usd": Decimal("55.00"),
        "min_price_usd": Decimal("45.00"),
        "max_price_usd": Decimal("80.00"),
        "base_weight_grams": 120,
        "processing_time_days": 3,
        "stock_type": StockType.READY_TO_SHIP,
        "hair_category": HairCategory.EXTENSION,
        "hair_grade": HairGrade.REMY_STEAM_PROCESSED,
        "texture_category": TextureCategory.STRAIGHT,
        "texture_pattern": "Natural Straight",
        "drawn_type": DrawnType.DOUBLE_DRAWN,
        "weft_type": WeftType.PU_SEAMLESS,
        "pieces_per_pack": 7,
        "moq": 1,
        "wholesale_tiers": [
            {"min_qty": 5, "discount_pct": 10},
        ],
        "variants": [
            {"length": "16 inch", "color": "1B Natural Black", "price_delta": Decimal(0), "weight_override_grams": 120, "stock_qty": 15},
            {"length": "20 inch", "color": "1B Natural Black", "price_delta": Decimal("12.00"), "weight_override_grams": 140, "stock_qty": 12},
            {"length": "24 inch", "color": "#2 Darkest Brown", "price_delta": Decimal("25.00"), "weight_override_grams": 165, "stock_qty": 8},
        ],
        "images": [
            "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=800",
            "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
            "https://images.unsplash.com/photo-1631729371254-42c2892f0e6e?w=800",
        ],
    },
    {
        "supplier_idx": 2,
        "category": "Extensions",
        "name": "Tape-In Seamless Extensions — Straight (40 pcs)",
        "slug": "tape-in-extensions-silky-straight",
        "description": (
            "40 pieces / 100g salon tape-in wefts. Ultra-thin PU seamless tabs lie completely flat "
            "against the scalp. Reusable up to 3 salon re-tapes."
        ),
        "base_price_usd": Decimal("60.00"),
        "min_price_usd": Decimal("50.00"),
        "max_price_usd": Decimal("85.00"),
        "base_weight_grams": 100,
        "processing_time_days": 3,
        "stock_type": StockType.READY_TO_SHIP,
        "hair_category": HairCategory.EXTENSION,
        "hair_grade": HairGrade.VIRGIN_UNPROCESSED,
        "texture_category": TextureCategory.STRAIGHT,
        "texture_pattern": "Bone Straight",
        "drawn_type": DrawnType.DOUBLE_DRAWN,
        "weft_type": WeftType.PU_SEAMLESS,
        "pieces_per_pack": 40,
        "moq": 1,
        "wholesale_tiers": [
            {"min_qty": 5, "discount_pct": 8},
            {"min_qty": 12, "discount_pct": 15},
        ],
        "variants": [
            {"length": "18 inch", "color": "1B Natural Black", "price_delta": Decimal(0), "weight_override_grams": 100, "stock_qty": 20},
            {"length": "22 inch", "color": "#613 Platinum Blonde", "price_delta": Decimal("22.00"), "weight_override_grams": 120, "stock_qty": 10},
        ],
        "images": [
            "https://images.unsplash.com/photo-1595959183082-7b570b7e08e2?w=800",
            "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=800",
        ],
    },
    {
        "supplier_idx": 3,
        "category": "Extensions",
        "name": "I-Tip Keratin Micro-Ring Extensions — Body Wave",
        "slug": "i-tip-keratin-extensions-wavy",
        "description": (
            "100 strands / 50g Italian keratin I-tip micro-bead extensions. Cold-fusion installation "
            "with zero glue or heat damage. Wears 3–4 months per salon install."
        ),
        "base_price_usd": Decimal("65.00"),
        "min_price_usd": Decimal("55.00"),
        "max_price_usd": Decimal("90.00"),
        "base_weight_grams": 50,
        "processing_time_days": 7,
        "stock_type": StockType.MADE_TO_ORDER,
        "hair_category": HairCategory.EXTENSION,
        "hair_grade": HairGrade.REMY_STEAM_PROCESSED,
        "texture_category": TextureCategory.WAVY,
        "texture_pattern": "Body Wave",
        "drawn_type": DrawnType.DOUBLE_DRAWN,
        "pieces_per_pack": 100,
        "variants": [
            {"length": "16 inch", "color": "Natural Black", "price_delta": Decimal(0), "weight_override_grams": 50, "stock_qty": 0},
            {"length": "20 inch", "color": "#4 Medium Brown", "price_delta": Decimal("12.00"), "weight_override_grams": 60, "stock_qty": 0},
        ],
        "images": [
            "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=800",
            "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
        ],
    },
    {
        "supplier_idx": 3,
        "category": "Extensions",
        "name": "Nano-Ring Invisible Bead Extensions — Deep Curly",
        "slug": "nano-ring-extensions-curly",
        "description": (
            "100 strands ultra-small nano-ring loop extensions. Discreet silicone bead holds firm "
            "even in humid coastal climates like Mombasa."
        ),
        "base_price_usd": Decimal("70.00"),
        "min_price_usd": Decimal("60.00"),
        "max_price_usd": Decimal("95.00"),
        "base_weight_grams": 50,
        "processing_time_days": 7,
        "stock_type": StockType.MADE_TO_ORDER,
        "hair_category": HairCategory.EXTENSION,
        "hair_grade": HairGrade.VIRGIN_UNPROCESSED,
        "texture_category": TextureCategory.CURLY,
        "texture_pattern": "Kinky Curly",
        "drawn_type": DrawnType.SINGLE_DRAWN,
        "pieces_per_pack": 100,
        "variants": [
            {"length": "14 inch", "color": "Natural Black", "price_delta": Decimal(0), "weight_override_grams": 50, "stock_qty": 0},
            {"length": "18 inch", "color": "Natural Black", "price_delta": Decimal("14.00"), "weight_override_grams": 60, "stock_qty": 0},
        ],
        "images": [
            "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=800",
            "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
        ],
    },
    {
        "supplier_idx": 0,
        "category": "Bulk Hair",
        "name": "Vietnamese Raw Bulk Hair — Single Donor Straight (100g)",
        "slug": "vn-raw-bulk-straight",
        "description": (
            "100g loose raw Vietnamese braiding/wig-making bulk hair from a single donor. "
            "Zero chemical processing, lifts cleanly to #613 blonde without tangling."
        ),
        "base_price_usd": Decimal("40.00"),
        "min_price_usd": Decimal("32.00"),
        "max_price_usd": Decimal("55.00"),
        "base_weight_grams": 100,
        "processing_time_days": 2,
        "stock_type": StockType.READY_TO_SHIP,
        "hair_category": HairCategory.BULK_HAIR,
        "hair_grade": HairGrade.RAW_SINGLE_DONOR,
        "texture_category": TextureCategory.STRAIGHT,
        "texture_pattern": "Natural Straight",
        "drawn_type": DrawnType.SINGLE_DRAWN,
        "moq": 1,
        "wholesale_tiers": [
            {"min_qty": 5, "discount_pct": 8},
            {"min_qty": 15, "discount_pct": 16},
        ],
        "variants": [
            {"length": "12 inch", "color": "1B Natural Black", "price_delta": Decimal(0), "weight_override_grams": 100, "stock_qty": 30},
            {"length": "16 inch", "color": "1B Natural Black", "price_delta": Decimal("8.00"), "weight_override_grams": 100, "stock_qty": 25},
            {"length": "20 inch", "color": "1B Natural Black", "price_delta": Decimal("18.00"), "weight_override_grams": 100, "stock_qty": 20},
        ],
        "images": [
            "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
            "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=800",
            "https://images.unsplash.com/photo-1595959183082-7b570b7e08e2?w=800",
        ],
    },
    {
        "supplier_idx": 1,
        "category": "Bulk Hair",
        "name": "Super Double Drawn Weft Bundles — Water Wave (100g)",
        "slug": "super-double-drawn-bulk-wavy",
        "description": (
            "100g double-machine weft bundle graded Super Double Drawn — thick uniform density "
            "from weft to ends for full sew-in bobs and bridal styling."
        ),
        "base_price_usd": Decimal("50.00"),
        "min_price_usd": Decimal("42.00"),
        "max_price_usd": Decimal("68.00"),
        "base_weight_grams": 100,
        "processing_time_days": 3,
        "stock_type": StockType.READY_TO_SHIP,
        "hair_category": HairCategory.MACHINE_WEFT,
        "hair_grade": HairGrade.VIRGIN_UNPROCESSED,
        "texture_category": TextureCategory.WAVY,
        "texture_pattern": "Water Wave",
        "drawn_type": DrawnType.SUPER_DOUBLE_DRAWN,
        "weft_type": WeftType.DOUBLE_MACHINE,
        "wholesale_tiers": [
            {"min_qty": 3, "discount_pct": 10},
            {"min_qty": 10, "discount_pct": 18},
        ],
        "variants": [
            {"length": "14 inch", "color": "1B Natural Black", "price_delta": Decimal(0), "weight_override_grams": 100, "stock_qty": 20},
            {"length": "18 inch", "color": "1B Natural Black", "price_delta": Decimal("10.00"), "weight_override_grams": 100, "stock_qty": 15},
            {"length": "22 inch", "color": "P4/27 Piano Highlights", "price_delta": Decimal("24.00"), "weight_override_grams": 115, "stock_qty": 12},
        ],
        "images": [
            "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=800",
            "https://images.unsplash.com/photo-1631729371254-42c2892f0e6e?w=800",
        ],
    },
    {
        "supplier_idx": 2,
        "category": "Bulk Hair",
        "name": "HD 4×4 Lace Closure — Bone Straight",
        "slug": "lace-closure-4x4-straight",
        "description": (
            "Ultra-thin 4×4 HD Swiss lace free-part closure. Pre-plucked natural baby hairs "
            "for seamless scalp melt with 3-bundle sew-ins."
        ),
        "base_price_usd": Decimal("35.00"),
        "min_price_usd": Decimal("28.00"),
        "max_price_usd": Decimal("50.00"),
        "base_weight_grams": 80,
        "processing_time_days": 5,
        "stock_type": StockType.MADE_TO_ORDER,
        "hair_category": HairCategory.CLOSURE,
        "hair_grade": HairGrade.VIRGIN_UNPROCESSED,
        "texture_category": TextureCategory.STRAIGHT,
        "texture_pattern": "Bone Straight",
        "drawn_type": DrawnType.DOUBLE_DRAWN,
        "lace_type": LaceType.HD_LACE,
        "lace_size": LaceSize.FOUR_BY_FOUR,
        "parting_style": "Free Part",
        "pre_plucked": True,
        "bleached_knots": True,
        "baby_hair": True,
        "variants": [
            {"length": "12 inch", "color": "1B Natural Black", "price_delta": Decimal(0), "weight_override_grams": 80, "stock_qty": 0},
            {"length": "16 inch", "color": "1B Natural Black", "price_delta": Decimal("10.00"), "weight_override_grams": 90, "stock_qty": 0},
        ],
        "images": [
            "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=800",
            "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
        ],
    },
    {
        "supplier_idx": 3,
        "category": "Bulk Hair",
        "name": "13×4 HD Lace Frontal — Loose Body Wave",
        "slug": "lace-frontal-13x4-body-wave",
        "description": (
            "Ear-to-ear 13×4 HD lace frontal in airy Body Wave texture. Covers the full "
            "hairline for versatile sleek styles and half-up installs."
        ),
        "base_price_usd": Decimal("45.00"),
        "min_price_usd": Decimal("38.00"),
        "max_price_usd": Decimal("62.00"),
        "base_weight_grams": 90,
        "processing_time_days": 6,
        "stock_type": StockType.MADE_TO_ORDER,
        "hair_category": HairCategory.FRONTAL,
        "hair_grade": HairGrade.VIRGIN_UNPROCESSED,
        "texture_category": TextureCategory.WAVY,
        "texture_pattern": "Body Wave",
        "drawn_type": DrawnType.DOUBLE_DRAWN,
        "lace_type": LaceType.HD_LACE,
        "lace_size": LaceSize.THIRTEEN_BY_FOUR,
        "parting_style": "Free Part",
        "pre_plucked": True,
        "bleached_knots": True,
        "baby_hair": True,
        "variants": [
            {"length": "12 inch", "color": "1B Natural Black", "price_delta": Decimal(0), "weight_override_grams": 90, "stock_qty": 0},
            {"length": "16 inch", "color": "1B Natural Black", "price_delta": Decimal("12.00"), "weight_override_grams": 105, "stock_qty": 0},
            {"length": "20 inch", "color": "1B Natural Black", "price_delta": Decimal("25.00"), "weight_override_grams": 125, "stock_qty": 0},
        ],
        "images": [
            "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
            "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=800",
        ],
    },
    {
        "supplier_idx": 3,
        "category": "Hair Care",
        "name": "Invisible Lace Melt Adhesive & Remover Mist Kit",
        "slug": "invisible-lace-melt-kit",
        "description": (
            "Humidity-resistant latex-free lace glue + precision applicator mist designed "
            "for HD and Transparent lace fronts. Gentle oil-based remover protects edges."
        ),
        "base_price_usd": Decimal("18.00"),
        "min_price_usd": Decimal("14.00"),
        "max_price_usd": Decimal("24.00"),
        "base_weight_grams": 180,
        "processing_time_days": 2,
        "stock_type": StockType.READY_TO_SHIP,
        "hair_category": HairCategory.LACE_ADHESIVE,
        "accessory_type": "Lace Melt & Edge Adhesive Kit",
        "pieces_per_pack": 2,
        "wholesale_tiers": [
            {"min_qty": 6, "discount_pct": 12},
            {"min_qty": 20, "discount_pct": 20},
        ],
        "variants": [
            {"color": "Clear Matte", "price_delta": Decimal(0), "weight_override_grams": 180, "stock_qty": 40},
            {"color": "Extreme Hold", "price_delta": Decimal("4.00"), "weight_override_grams": 210, "stock_qty": 25},
        ],
        "images": [
            "https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=800",
            "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=800",
        ],
    },
    {
        "supplier_idx": 3,
        "category": "Hair Care",
        "name": "Mulberry Silk Satin Bonnet & Wide-Tooth Comb Care Set",
        "slug": "silk-satin-bonnet-care-set",
        "description": (
            "Double-lined mulberry satin sleeping bonnet paired with a snag-free wide-tooth "
            "detangling comb and edge brush to keep raw wigs frizz-free overnight."
        ),
        "base_price_usd": Decimal("14.00"),
        "min_price_usd": Decimal("10.00"),
        "max_price_usd": Decimal("20.00"),
        "base_weight_grams": 140,
        "processing_time_days": 2,
        "stock_type": StockType.READY_TO_SHIP,
        "hair_category": HairCategory.HAIR_CARE,
        "accessory_type": "Satin Care & Detangling Kit",
        "pieces_per_pack": 3,
        "variants": [
            {"color": "Champagne Gold", "price_delta": Decimal(0), "weight_override_grams": 140, "stock_qty": 50},
            {"color": "Espresso Brown", "price_delta": Decimal(0), "weight_override_grams": 140, "stock_qty": 45},
        ],
        "images": [
            "https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=800",
            "https://images.unsplash.com/photo-1631729371254-42c2892f0e6e?w=800",
        ],
    },
]

CATEGORIES = list(CATEGORIES_META.keys())


async def _get_or_create_supplier(db: AsyncSession, data: dict) -> Supplier:
    existing = (await db.execute(select(Supplier).where(Supplier.email == data["email"]))).scalar_one_or_none()
    if existing:
        print(f"  -> Supplier already exists: {data['name']}")
        return existing

    user_email = data["email"]
    user = (await db.execute(select(User).where(User.email == user_email))).scalar_one_or_none()
    if user is None:
        from app.core.security import hash_password

        user = User(
            name=data["name"],
            email=user_email,
            password_hash=hash_password("SupplierPOC2025!"),
            role=UserRole.SUPPLIER,
            preferred_locale="vi",
            is_active=True,
        )
        db.add(user)
        await db.flush()

    supplier = Supplier(
        name=data["name"],
        country=data["country"],
        email=data["email"],
        whatsapp_number=data["whatsapp_number"],
        default_margin_pct=data["default_margin_pct"],
        user_id=user.id,
        status="active",
    )
    db.add(supplier)
    await db.flush()
    print(f"  + Created supplier: {data['name']}")
    return supplier


async def _get_or_create_category(db: AsyncSession, name: str) -> Category:
    meta = CATEGORIES_META.get(name, {})
    existing = (await db.execute(select(Category).where(Category.name == name))).scalar_one_or_none()
    if existing:
        if not existing.image_url and meta.get("image_url"):
            existing.image_url = str(meta["image_url"])
        existing.is_featured = True
        if meta.get("sort_order") is not None:
            existing.sort_order = int(meta["sort_order"])
        return existing
    cat = Category(
        name=name,
        slug=name.lower().replace(" ", "-"),
        image_url=str(meta["image_url"]) if meta.get("image_url") else None,
        is_featured=True,
        sort_order=int(meta.get("sort_order", 0)),
    )
    db.add(cat)
    await db.flush()
    print(f"  + Created category: {name}")
    return cat


async def _get_or_create_user(
    db: AsyncSession,
    name: str,
    email: str,
    password: str,
    role: UserRole,
    *,
    preferred_locale: str = "en",
    preferred_country_code: str = "KE",
    assigned_country_code: str | None = None,
) -> User:
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user:
        if assigned_country_code and not user.assigned_country_code:
            user.assigned_country_code = assigned_country_code
        return user
    from app.core.security import hash_password

    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        role=role,
        preferred_locale=preferred_locale,
        preferred_country_code=preferred_country_code,
        assigned_country_code=assigned_country_code,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    print(f"  + Created user: {email} ({role.value})")
    return user


async def _upsert_product(db: AsyncSession, supplier: Supplier, category: Category, data: dict) -> Product:
    existing = (await db.execute(select(Product).where(Product.slug == data["slug"]))).scalar_one_or_none()
    if existing is not None:
        # Backfill Vietnamese hair domain fields and heal any legacy broken Unsplash URLs.
        for field in (
            "hair_grade",
            "texture_pattern",
            "lace_type",
            "lace_size",
            "cap_size",
            "weft_type",
            "parting_style",
            "pieces_per_pack",
            "moq",
            "wholesale_tiers",
            "pre_plucked",
            "bleached_knots",
            "baby_hair",
            "glueless_elastic_band",
            "accessory_type",
        ):
            if field in data and data[field] is not None:
                setattr(existing, field, data[field])

        imgs = (await db.execute(select(ProductImage).where(ProductImage.product_id == existing.id))).scalars().all()
        for img in imgs:
            if img.url in _BROKEN_IMAGE_REPLACEMENTS:
                img.url = _BROKEN_IMAGE_REPLACEMENTS[img.url]

        variants = (
            await db.execute(select(ProductVariant).where(ProductVariant.product_id == existing.id))
        ).scalars().all()
        for v in variants:
            if v.length and v.length_inches is None:
                v.length_inches = parse_length_inches(v.length)
        print(f"  -> Backfilled existing product: {data['name']}")
        return existing

    product = Product(
        name=data["name"],
        slug=data["slug"],
        category_id=category.id,
        supplier_id=supplier.id,
        description=data["description"],
        base_price_usd=data["base_price_usd"],
        min_price_usd=data.get("min_price_usd"),
        max_price_usd=data.get("max_price_usd"),
        base_weight_grams=data["base_weight_grams"],
        processing_time_days=data.get("processing_time_days", 7),
        stock_type=data.get("stock_type", StockType.MADE_TO_ORDER),
        hair_category=data.get("hair_category", HairCategory.BULK_HAIR),
        texture_category=data.get("texture_category"),
        drawn_type=data.get("drawn_type"),
        wig_construction=data.get("wig_construction"),
        accessory_type=data.get("accessory_type"),
        hair_grade=data.get("hair_grade"),
        texture_pattern=data.get("texture_pattern"),
        lace_type=data.get("lace_type"),
        lace_size=data.get("lace_size"),
        cap_size=data.get("cap_size"),
        weft_type=data.get("weft_type"),
        parting_style=data.get("parting_style"),
        pieces_per_pack=data.get("pieces_per_pack"),
        moq=data.get("moq", 1),
        wholesale_tiers=data.get("wholesale_tiers"),
        pre_plucked=data.get("pre_plucked", False),
        bleached_knots=data.get("bleached_knots", False),
        baby_hair=data.get("baby_hair", False),
        glueless_elastic_band=data.get("glueless_elastic_band", False),
        country_of_origin="VN",
        status=ProductStatus.PUBLISHED,
    )
    db.add(product)
    await db.flush()

    for idx, vdata in enumerate(data.get("variants", [])):
        sku = f"{data['slug'].upper()[:12]}-{idx + 1:02d}"
        tex_cat = data.get("texture_category")
        variant = ProductVariant(
            product_id=product.id,
            sku=sku,
            length=vdata.get("length"),
            length_inches=parse_length_inches(vdata.get("length")),
            density=vdata.get("density"),
            color=vdata.get("color"),
            texture=data.get("texture_pattern") or (tex_cat.value if tex_cat else None),
            price_delta_usd=vdata.get("price_delta", Decimal(0)),
            stock_qty=vdata.get("stock_qty", 0),
            weight_override_grams=vdata.get("weight_override_grams"),
        )
        db.add(variant)

    for order_idx, img_url in enumerate(data.get("images", [])[:8]):
        db.add(ProductImage(product_id=product.id, url=img_url, sort_order=order_idx))

    print(f"  + Created product: {data['name']} ({len(data.get('variants', []))} variants)")
    return product


async def _seed_reference_taxonomy(db: AsyncSession) -> None:
    for idx, (name, hex_swatch) in enumerate(STANDARD_HAIR_COLORS):
        existing = (await db.execute(select(HairColor).where(HairColor.name == name))).scalar_one_or_none()
        if existing is None:
            db.add(HairColor(name=name, hex_swatch=hex_swatch, sort_order=idx))
    for idx, (inches, cm) in enumerate(STANDARD_HAIR_LENGTHS):
        existing = (await db.execute(select(HairLength).where(HairLength.inches == inches))).scalar_one_or_none()
        if existing is None:
            db.add(HairLength(inches=inches, cm=cm, sort_order=idx))


async def _seed_homepage_Showcase(db: AsyncSession, products: list[Product]) -> None:
    banner_translations = [
        {
            "fr": {
                "headline": "Cheveux Vietnamiens 100 % Bruts, Expédiés par Avion depuis le Vietnam",
                "subheadline": "Perruques HD Lace, Boules Donneur Unique & Prix de Gros — Contrôle Qualité & Tarifs Rendus Locaux.",
                "cta_label": "Voir la Collection",
            },
            "vi": {
                "headline": "Tóc Thật Việt Nam 100% — Vận Chuyển Hàng Không Toàn Châu Phi",
                "subheadline": "Tóc Giả HD Lace, Tóc Bó Tuyển Chọn & Giá Sỉ Tận Xưởng — Kiểm Tra Chất Lượng Tại Kho Việt Nam.",
                "cta_label": "Khám Phá Bộ Sưu Tập",
            },
        },
        {
            "fr": {
                "headline": "Consolidation Express depuis le Vietnam — 5 à 10 Jours",
                "subheadline": "Stock prêt à expédier et unités HD Lace sur mesure pour acheteurs et salons professionnels.",
                "cta_label": "Stock Prêt à Expédier",
            },
            "vi": {
                "headline": "Gom Kiện Nhanh Từ Việt Nam — 5 Đến 10 Ngày",
                "subheadline": "Hàng có sẵn và gia công ren HD theo yêu cầu riêng cho các salon và đại lý châu Phi.",
                "cta_label": "Xem Hàng Có Sẵn",
            },
        },
    ]
    existing_banners = (await db.execute(select(HomepageBanner).order_by(HomepageBanner.sort_order))).scalars().all()
    if not existing_banners:
        db.add_all([
            HomepageBanner(
                image_url="https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?w=1400",
                headline="100% Raw Vietnamese Hair, Air-Freighted from Vietnam",
                subheadline="HD Lace Wigs, Single-Donor Bundles & Salon Wholesale — Verified QC & Local Landed Pricing.",
                cta_label="Shop Collection",
                cta_url="/products",
                sort_order=0,
                is_active=True,
                translations=banner_translations[0],
            ),
            HomepageBanner(
                image_url="https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=1400",
                headline="Vietnam Express Air Consolidation — 5 to 10 Days",
                subheadline="Ready-to-ship stock plus custom-made HD lace units crafted directly for buyers and salons across Africa.",
                cta_label="Explore Ready Stock",
                cta_url="/products?category=extensions",
                sort_order=1,
                is_active=True,
                translations=banner_translations[1],
            ),
        ])
        print("  + Created 2 Homepage Banners")
    else:
        for idx, b in enumerate(existing_banners[:2]):
            if not b.translations:
                b.translations = banner_translations[idx]

    existing_placements = (await db.execute(select(HomepageProductPlacement))).scalars().all()
    if not existing_placements and products:
        now = datetime.now(UTC)
        featured_targets = products[:4]
        for idx, prod in enumerate(featured_targets):
            db.add(
                HomepageProductPlacement(
                    product_id=prod.id,
                    section=HomepagePlacementSection.FEATURED,
                    sort_order=idx,
                    is_active=True,
                )
            )
        deal_targets = products[2:5] if len(products) >= 5 else products[:2]
        for idx, prod in enumerate(deal_targets):
            deal_price = (Decimal(prod.base_price_usd) * Decimal("0.98")).quantize(Decimal("0.01"))
            db.add(
                HomepageProductPlacement(
                    product_id=prod.id,
                    section=HomepagePlacementSection.DEAL,
                    sale_price_usd=deal_price,
                    starts_at=now - timedelta(hours=1),
                    ends_at=now + timedelta(days=14),
                    sort_order=idx,
                    is_active=True,
                )
            )
        print("  + Created Homepage Featured & Deal Placements")


async def seed() -> None:
    engine = create_async_engine(settings.database_url, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        print("\nSeeding Hiar Business Vietnam-to-Kenya catalog & platform data...\n")

        admin = await _get_or_create_user(db, "System Admin", "admin@hiarbusiness.com", "AdminPass123!", UserRole.ADMIN)
        await _get_or_create_user(
            db,
            "Vietnam Warehouse Ops",
            "warehouse@cherubim.vn",
            "WarehousePass123!",
            UserRole.WAREHOUSE,
            preferred_locale="vi",
        )
        await _get_or_create_user(
            db,
            "Kenya Operations",
            "kenyaops@hiarbusiness.com",
            "KenyaOpsPass123!",
            UserRole.KENYA_OPS,
            preferred_locale="en",
            preferred_country_code="KE",
            assigned_country_code="KE",
        )
        await _get_or_create_user(
            db,
            "Cameroon Desk Rep",
            "cmrep@hiarbusiness.com",
            "CountryRepPass123!",
            UserRole.COUNTRY_REP,
            preferred_locale="fr",
            preferred_country_code="CM",
            assigned_country_code="CM",
        )
        await _get_or_create_user(
            db,
            "Nairobi Salon Buyer",
            "customer@example.com",
            "CustomerPass123!",
            UserRole.CUSTOMER,
        )
        await db.commit()

        pricing_row = (await db.execute(select(PricingSetting).where(PricingSetting.id == "global"))).scalar_one_or_none()
        if not pricing_row:
            db.add(PricingSetting(
                id="global",
                commission_pct=Decimal("15.00"),
                shipping_per_kg_usd=Decimal("60.00"),
                packaging_fee_usd=Decimal("2.00"),
                kes_adjustment=Decimal("0.00"),
            ))

        await ensure_country_seed_data(db, admin.id)
        await db.commit()

        await _seed_reference_taxonomy(db)

        categories: dict[str, Category] = {}
        for cat_name in CATEGORIES:
            categories[cat_name] = await _get_or_create_category(db, cat_name)
        await db.commit()

        suppliers: list[Supplier] = []
        for supplier_data in SUPPLIERS:
            suppliers.append(await _get_or_create_supplier(db, supplier_data))
        await db.commit()

        created_products: list[Product] = []
        for product_data in PRODUCTS:
            supplier = suppliers[product_data["supplier_idx"]]
            category = categories[product_data["category"]]
            created_products.append(await _upsert_product(db, supplier, category, product_data))
        await db.commit()

        await _seed_homepage_Showcase(db, created_products)
        await db.commit()

        if created_products:
            p1 = created_products[0]
            existing_promo = (
                await db.execute(select(SupplierPromotionRequest).where(SupplierPromotionRequest.product_id == p1.id))
            ).scalars().first()
            if not existing_promo:
                db.add(SupplierPromotionRequest(
                    supplier_id=p1.supplier_id,
                    product_id=p1.id,
                    slot_type=PromotionSlot.FLASH_DEAL,
                    rate_usd=Decimal("80.00"),
                    duration_days=7,
                    status=PromotionStatus.PENDING,
                    custom_headline="Flash Sale 15% OFF for Nairobi Salons",
                ))
            if len(created_products) > 1:
                p2 = created_products[1]
                existing_promo2 = (
                    await db.execute(select(SupplierPromotionRequest).where(SupplierPromotionRequest.product_id == p2.id))
                ).scalars().first()
                if not existing_promo2:
                    now = datetime.now(UTC)
                    db.add(SupplierPromotionRequest(
                        supplier_id=p2.supplier_id,
                        product_id=p2.id,
                        slot_type=PromotionSlot.HERO_BANNER,
                        rate_usd=Decimal("150.00"),
                        duration_days=7,
                        status=PromotionStatus.ACTIVE,
                        start_date=now,
                        end_date=now + timedelta(days=7),
                        custom_headline="Premium Single-Donor Hair in Bulk",
                        reviewed_by_id=admin.id,
                        impressions_count=1240,
                        clicks_count=88,
                        orders_count=6,
                    ))
            await db.commit()

        print("\nPlatform seed complete! All catalog, taxonomy, and homepage showcase data ready.\n")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
