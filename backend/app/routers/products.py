import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user_optional, get_db
from app.core.locale import resolve_locale
from app.models.catalog import HairColor, HairLength, Product
from app.models.enums import CapSize, HairGrade, LaceSize, LaceType, StockType, WeftType
from app.models.identity import User
from app.schemas.products import (
    CategoryOut,
    HairColorRefOut,
    HairLengthRefOut,
    ProductDetailOut,
    ProductImagePublicOut,
    ProductListItemOut,
    ProductListOut,
    ProductVariantPublicOut,
    ReviewPublicOut,
    SupplierPublicOut,
    TaxonomyOptionsOut,
    VariantFacetsOut,
    WholesaleTierOut,
)
from app.services import cart_breakdown as cart_breakdown_service
from app.services import homepage as homepage_service
from app.services import product_catalog
from app.services.pricing_engine import compute_retail_price
from app.services.pricing_settings import get_pricing_settings
from app.services.product_taxonomy import (
    STANDARD_HAIR_COLORS,
    STANDARD_HAIR_LENGTHS,
    STANDARD_PARTING_STYLES,
    STANDARD_TEXTURE_PATTERNS,
)
from app.services.translations import pick_localized_text

router = APIRouter(tags=["products"])

DEFAULT_PAGE_SIZE = 12


def _list_item(
    product: Product,
    rating: tuple[float | None, int],
    *,
    default_commission_pct: Decimal,
    sale_price_usd: Decimal | None = None,
    locale: str = "en",
) -> ProductListItemOut:
    average_rating, review_count = rating
    margin_pct = cart_breakdown_service.effective_margin_pct(
        product.supplier, default_commission_pct
    )
    retail_base = compute_retail_price(Decimal(product.base_price_usd), margin_pct)
    localized_name = (
        pick_localized_text(product.name, product.translations, locale, "name") or product.name
    )
    return ProductListItemOut(
        id=product.id,
        slug=product.slug,
        name=localized_name,
        base_price_usd=retail_base,
        sale_price_usd=sale_price_usd,
        country_of_origin=product.country_of_origin,
        hair_category=product.hair_category,
        hair_grade=product.hair_grade,
        texture_pattern=product.texture_pattern,
        lace_type=product.lace_type,
        lace_size=product.lace_size,
        cap_size=product.cap_size,
        weft_type=product.weft_type,
        moq=product.moq,
        stock_type=product.stock_type or StockType.MADE_TO_ORDER,
        processing_time_days=product.processing_time_days,
        has_variants=bool(product.variants),
        image_url=product.images[0].url if product.images else None,
        average_rating=average_rating,
        review_count=review_count,
    )


@router.get("/products", response_model=ProductListOut)
async def list_products(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
    lang: str | None = None,
    category: str | None = None,
    supplier_id: uuid.UUID | None = None,
    q: str | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    length: str | None = None,
    texture: str | None = None,
    color: str | None = None,
    sort: product_catalog.SortOption = "newest",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=60),
) -> ProductListOut:
    locale = resolve_locale(request, current_user, lang)
    settings = await get_pricing_settings(db)
    default_commission = Decimal(settings.commission_pct)
    filters = product_catalog.ProductFilters(
        category_slug=category,
        supplier_id=supplier_id,
        search=q,
        min_price_usd=min_price,
        max_price_usd=max_price,
        length=length,
        texture=texture,
        color=color,
        sort=sort,
    )
    products, total, ratings = await product_catalog.list_published_products(
        db, filters, page=page, page_size=page_size, default_commission_pct=default_commission
    )
    deal_prices = await cart_breakdown_service.get_active_deal_prices(db, [p.id for p in products])
    return ProductListOut(
        items=[
            _list_item(
                p,
                ratings.get(p.id, (None, 0)),
                default_commission_pct=default_commission,
                sale_price_usd=deal_prices.get(p.id),
                locale=locale,
            )
            for p in products
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


# Registered before /products/{slug} - FastAPI/Starlette matches routes in
# declaration order, and "facets"/"taxonomy" would otherwise be captured as a slug.
@router.get("/products/facets", response_model=VariantFacetsOut)
async def get_product_facets(db: AsyncSession = Depends(get_db)) -> VariantFacetsOut:
    lengths, textures, colors = await product_catalog.list_variant_facets(db)
    return VariantFacetsOut(lengths=lengths, textures=textures, colors=colors)


@router.get("/products/taxonomy", response_model=TaxonomyOptionsOut)
async def get_product_taxonomy(db: AsyncSession = Depends(get_db)) -> TaxonomyOptionsOut:
    db_colors = (
        (await db.execute(select(HairColor).order_by(HairColor.sort_order, HairColor.name)))
        .scalars()
        .all()
    )
    db_lengths = (
        (await db.execute(select(HairLength).order_by(HairLength.sort_order, HairLength.inches)))
        .scalars()
        .all()
    )

    hair_colors = (
        [HairColorRefOut(name=c.name, hex_swatch=c.hex_swatch) for c in db_colors]
        if db_colors
        else [HairColorRefOut(name=n, hex_swatch=h) for n, h in STANDARD_HAIR_COLORS]
    )
    hair_lengths = (
        [HairLengthRefOut(inches=l.inches, cm=l.cm) for l in db_lengths]
        if db_lengths
        else [HairLengthRefOut(inches=inc, cm=cm) for inc, cm in STANDARD_HAIR_LENGTHS]
    )
    return TaxonomyOptionsOut(
        hair_colors=hair_colors,
        hair_lengths=hair_lengths,
        texture_patterns=STANDARD_TEXTURE_PATTERNS,
        parting_styles=STANDARD_PARTING_STYLES,
        hair_grades=list(HairGrade),
        lace_types=list(LaceType),
        lace_sizes=list(LaceSize),
        cap_sizes=list(CapSize),
        weft_types=list(WeftType),
    )


@router.get("/products/{slug}", response_model=ProductDetailOut)
async def get_product(
    slug: str,
    request: Request,
    lang: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> ProductDetailOut:
    locale = resolve_locale(request, current_user, lang)
    try:
        product, reviews = await product_catalog.get_product_by_slug(db, slug)
    except product_catalog.ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    settings = await get_pricing_settings(db)
    margin_pct = cart_breakdown_service.effective_margin_pct(
        product.supplier, Decimal(settings.commission_pct)
    )
    deal = await homepage_service.get_active_deal_for_product(db, product.id)

    localized_name = (
        pick_localized_text(product.name, product.translations, locale, "name") or product.name
    )
    localized_description = (
        pick_localized_text(product.description, product.translations, locale, "description")
        or product.description
    )
    localized_cat_name = (
        pick_localized_text(
            product.category.name,
            product.category.translations,
            locale,
            "name",
            fallback_category=True,
        )
        or product.category.name
    )

    return ProductDetailOut(
        id=product.id,
        slug=product.slug,
        name=localized_name,
        description=localized_description,
        category=CategoryOut(
            id=product.category.id,
            name=localized_cat_name,
            slug=product.category.slug,
            parent_id=product.category.parent_id,
            image_url=product.category.image_url,
        ),
        supplier=SupplierPublicOut(
            id=product.supplier.id, name=product.supplier.name, country=product.supplier.country
        ),
        country_of_origin=product.country_of_origin,
        base_price_usd=compute_retail_price(Decimal(product.base_price_usd), margin_pct),
        hair_category=product.hair_category,
        hair_length=product.hair_length,
        texture=product.texture,
        color=product.color,
        quality=product.quality,
        accessory_type=product.accessory_type,
        processing_time_days=product.processing_time_days,
        stock_type=product.stock_type or StockType.MADE_TO_ORDER,
        base_weight_grams=product.base_weight_grams,
        drawn_type=product.drawn_type,
        texture_category=product.texture_category,
        attachment_type=product.attachment_type,
        tip_type=product.tip_type,
        wig_construction=product.wig_construction,
        wig_cap_size=product.wig_cap_size,
        wig_features=product.wig_features,
        hair_grade=product.hair_grade,
        texture_pattern=product.texture_pattern,
        lace_type=product.lace_type,
        lace_size=product.lace_size,
        cap_size=product.cap_size,
        weft_type=product.weft_type,
        parting_style=product.parting_style,
        pieces_per_pack=product.pieces_per_pack,
        moq=product.moq,
        wholesale_tiers=[WholesaleTierOut(**t) for t in (product.wholesale_tiers or [])],
        pre_plucked=product.pre_plucked,
        bleached_knots=product.bleached_knots,
        baby_hair=product.baby_hair,
        glueless_elastic_band=product.glueless_elastic_band,
        video_url=product.video_url,
        video_is_uploaded=bool(product.video_public_id),
        variants=[
            ProductVariantPublicOut(
                id=v.id,
                sku=v.sku,
                length=v.length,
                length_inches=v.length_inches,
                density=v.density,
                texture=v.texture,
                color=v.color,
                price_delta_usd=compute_retail_price(Decimal(v.price_delta_usd), margin_pct)
                if v.price_delta_usd
                else Decimal(0),
                stock_qty=v.stock_qty,
                weight_override_grams=v.weight_override_grams,
            )
            for v in product.variants
        ],
        images=[
            ProductImagePublicOut(
                id=i.id,
                variant_id=i.variant_id,
                url=i.url,
                alt_text=i.alt_text,
                sort_order=i.sort_order,
            )
            for i in sorted(product.images, key=lambda i: i.sort_order)
        ],
        reviews=[
            ReviewPublicOut(
                id=r.id,
                rating=r.rating,
                body=r.body,
                user_name=r.user.name,
                created_at=r.created_at,
            )
            for r in reviews
        ],
        average_rating=product_catalog.average_rating(reviews),
        sale_price_usd=deal.sale_price_usd if deal else None,
        deal_ends_at=deal.ends_at if deal else None,
    )


@router.get("/categories", response_model=list[CategoryOut])
async def list_categories(
    request: Request,
    lang: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> list[CategoryOut]:
    locale = resolve_locale(request, current_user, lang)
    categories = await product_catalog.list_categories(db)
    return [
        CategoryOut(
            id=c.id,
            name=pick_localized_text(c.name, c.translations, locale, "name", fallback_category=True)
            or c.name,
            slug=c.slug,
            parent_id=c.parent_id,
            image_url=c.image_url,
        )
        for c in categories
    ]


@router.get("/suppliers", response_model=list[SupplierPublicOut])
async def list_suppliers(db: AsyncSession = Depends(get_db)) -> list[SupplierPublicOut]:
    suppliers = await product_catalog.list_active_suppliers(db)
    return [SupplierPublicOut(id=s.id, name=s.name, country=s.country) for s in suppliers]
