import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import (
    AttachmentType,
    CapSize,
    DrawnType,
    HairCategory,
    HairGrade,
    LaceSize,
    LaceType,
    StockType,
    TextureCategory,
    TipType,
    WeftType,
    WigConstruction,
)


class WholesaleTierOut(BaseModel):
    min_qty: int
    discount_pct: Decimal


class CategoryOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    parent_id: uuid.UUID | None
    image_url: str | None = None


class SupplierPublicOut(BaseModel):
    """Public storefront view of a Supplier - deliberately narrower than
    admin_suppliers.SupplierOut, which also exposes email/whatsapp_number/
    default_margin_pct (internal business terms, not for public display)."""

    id: uuid.UUID
    name: str
    country: str


class ProductListItemOut(BaseModel):
    id: uuid.UUID
    slug: str
    name: str
    base_price_usd: Decimal
    sale_price_usd: Decimal | None = None
    deal_ends_at: datetime | None = None
    country_of_origin: str
    hair_category: HairCategory
    hair_grade: HairGrade | None = None
    texture_pattern: str | None = None
    lace_type: LaceType | None = None
    lace_size: LaceSize | None = None
    cap_size: CapSize | None = None
    weft_type: WeftType | None = None
    moq: int = 1
    stock_type: StockType = StockType.MADE_TO_ORDER
    processing_time_days: int = 7
    has_variants: bool = False
    image_url: str | None
    average_rating: float | None
    review_count: int


class ProductListOut(BaseModel):
    items: list[ProductListItemOut]
    total: int
    page: int
    page_size: int


class ProductVariantPublicOut(BaseModel):
    id: uuid.UUID
    sku: str
    length: str | None
    length_inches: int | None
    density: str | None
    texture: str | None
    color: str | None
    price_delta_usd: Decimal
    stock_qty: int
    weight_override_grams: int | None


class ProductImagePublicOut(BaseModel):
    id: uuid.UUID
    variant_id: uuid.UUID | None
    url: str
    alt_text: str | None
    sort_order: int


class ReviewPublicOut(BaseModel):
    id: uuid.UUID
    rating: int
    body: str
    user_name: str
    created_at: datetime


class ProductDetailOut(BaseModel):
    id: uuid.UUID
    slug: str
    name: str
    description: str
    category: CategoryOut
    supplier: SupplierPublicOut
    country_of_origin: str
    base_price_usd: Decimal
    hair_category: HairCategory
    hair_length: str | None
    texture: str | None
    color: str | None
    quality: str | None
    accessory_type: str | None
    processing_time_days: int
    stock_type: StockType = StockType.MADE_TO_ORDER
    base_weight_grams: int
    drawn_type: DrawnType | None
    texture_category: TextureCategory | None
    attachment_type: AttachmentType | None
    tip_type: TipType | None
    wig_construction: WigConstruction | None
    wig_cap_size: str | None
    wig_features: list[str]
    hair_grade: HairGrade | None = None
    texture_pattern: str | None = None
    lace_type: LaceType | None = None
    lace_size: LaceSize | None = None
    cap_size: CapSize | None = None
    weft_type: WeftType | None = None
    parting_style: str | None = None
    pieces_per_pack: int | None = None
    moq: int = 1
    wholesale_tiers: list[WholesaleTierOut] = Field(default_factory=list)
    pre_plucked: bool = False
    bleached_knots: bool = False
    baby_hair: bool = False
    glueless_elastic_band: bool = False
    video_url: str | None = None
    video_is_uploaded: bool = False
    variants: list[ProductVariantPublicOut] = Field(default_factory=list)
    images: list[ProductImagePublicOut] = Field(default_factory=list)
    reviews: list[ReviewPublicOut] = Field(default_factory=list)
    average_rating: float | None
    # Populated when an active HomepageProductPlacement(section=DEAL) exists
    # for this product - see services/homepage.py::get_active_deal_for_product.
    sale_price_usd: Decimal | None = None
    deal_ends_at: datetime | None = None


class HairColorRefOut(BaseModel):
    name: str
    hex_swatch: str | None = None


class HairLengthRefOut(BaseModel):
    inches: int
    cm: int


class TaxonomyOptionsOut(BaseModel):
    hair_colors: list[HairColorRefOut]
    hair_lengths: list[HairLengthRefOut]
    texture_patterns: list[str]
    parting_styles: list[str]
    hair_grades: list[HairGrade]
    lace_types: list[LaceType]
    lace_sizes: list[LaceSize]
    cap_sizes: list[CapSize]
    weft_types: list[WeftType]


class VariantFacetsOut(BaseModel):
    lengths: list[str]
    textures: list[str]
    colors: list[str]
