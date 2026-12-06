import uuid
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models.enums import (
    AttachmentType,
    CapSize,
    DrawnType,
    HairCategory,
    HairGrade,
    LaceSize,
    LaceType,
    ProductStatus,
    StockType,
    TextureCategory,
    TipType,
    WeftType,
    WigConstruction,
)
from app.schemas.admin_products import WholesaleTierIn


class SupplierProductRequest(BaseModel):
    """Same shape as admin_products.ProductRequest minus supplier_id and
    country_of_origin - both are set server-side (from the caller's own
    Supplier record) and never trusted from the request body, mirroring the
    old app's requireSupplierWithRecord()-scoped server actions."""

    name: str = Field(min_length=1)
    category_id: uuid.UUID
    description: str = Field(min_length=1)
    base_price_usd: Decimal = Field(gt=0)
    hair_category: HairCategory = HairCategory.BULK_HAIR
    hair_length: str | None = None
    texture: str | None = None
    color: str | None = None
    quality: str | None = None
    accessory_type: str | None = None
    processing_time_days: int = Field(default=7, ge=0, le=90)
    base_weight_grams: int = Field(default=200, gt=0, le=50000)
    status: ProductStatus = ProductStatus.DRAFT
    stock_type: StockType = StockType.MADE_TO_ORDER
    drawn_type: DrawnType | None = None
    texture_category: TextureCategory | None = None
    attachment_type: AttachmentType | None = None
    tip_type: TipType | None = None
    wig_construction: WigConstruction | None = None
    wig_cap_size: str | None = None
    wig_features: list[str] = Field(default_factory=list)
    hair_grade: HairGrade | None = None
    texture_pattern: str | None = None
    lace_type: LaceType | None = None
    lace_size: LaceSize | None = None
    cap_size: CapSize | None = None
    weft_type: WeftType | None = None
    parting_style: str | None = None
    pieces_per_pack: int | None = Field(default=None, gt=0, le=500)
    moq: int = Field(default=1, ge=1, le=500)
    wholesale_tiers: list[WholesaleTierIn] = Field(default_factory=list)
    pre_plucked: bool = False
    bleached_knots: bool = False
    baby_hair: bool = False
    glueless_elastic_band: bool = False
    video_url: str | None = None
    translations: dict[str, dict[str, str]] | None = None

    @field_validator("video_url")
    @classmethod
    def validate_video_url(cls, v: str | None) -> str | None:
        if v is not None and v.strip():
            cleaned = v.strip()
            if cleaned.startswith("/uploads/") and ".." not in cleaned.split("/"):
                return cleaned
            if not cleaned.startswith(("http://", "https://")):
                raise ValueError("Video URL must start with http:// or https://")
            return cleaned
        return None


class SupplierVariantRequest(BaseModel):
    sku: str = Field(min_length=1)
    length: str | None = None
    density: str | None = None
    texture: str | None = None
    color: str | None = None
    price_delta_usd: Decimal = Decimal(0)
    stock_qty: int = Field(default=0, ge=0)
    weight_override_grams: int | None = Field(default=None, gt=0, le=50000)


class SupplierProductVariantOut(BaseModel):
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


class SupplierProductImageOut(BaseModel):
    id: uuid.UUID
    variant_id: uuid.UUID | None
    url: str
    alt_text: str | None
    sort_order: int


class SupplierProductOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    category_id: uuid.UUID
    description: str
    country_of_origin: str
    base_price_usd: Decimal
    hair_category: HairCategory
    hair_length: str | None
    texture: str | None
    color: str | None
    quality: str | None
    accessory_type: str | None
    processing_time_days: int
    base_weight_grams: int
    status: ProductStatus
    stock_type: StockType = StockType.MADE_TO_ORDER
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
    wholesale_tiers: list[WholesaleTierIn] = Field(default_factory=list)
    pre_plucked: bool = False
    bleached_knots: bool = False
    baby_hair: bool = False
    glueless_elastic_band: bool = False
    video_url: str | None = None
    video_is_uploaded: bool = False
    translations: dict[str, dict[str, str]] | None = None
    variants: list[SupplierProductVariantOut] = Field(default_factory=list)
    images: list[SupplierProductImageOut] = Field(default_factory=list)
