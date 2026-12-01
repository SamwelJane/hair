from decimal import Decimal

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user_optional, get_db
from app.core.locale import resolve_locale
from app.models.catalog import Product
from app.models.homepage import HomepageProductPlacement
from app.models.identity import User
from app.schemas.homepage import BannerOut, CategoryTileOut, HomepageContentOut, HomepageProductOut
from app.services import cart_breakdown as cart_breakdown_service
from app.services import homepage as homepage_service
from app.services.pricing_engine import compute_retail_price
from app.services.pricing_settings import get_pricing_settings
from app.services.translations import pick_localized_text

router = APIRouter(tags=["homepage"])


def _homepage_product_out(
    placement: HomepageProductPlacement,
    product: Product,
    rating: tuple[float | None, int],
    *,
    default_commission_pct: Decimal,
    locale: str = "en",
) -> HomepageProductOut:
    average_rating, review_count = rating
    margin_pct = cart_breakdown_service.effective_margin_pct(product.supplier, default_commission_pct)
    localized_name = pick_localized_text(product.name, product.translations, locale, "name") or product.name
    return HomepageProductOut(
        id=product.id,
        slug=product.slug,
        name=localized_name,
        image_url=product.images[0].url if product.images else None,
        base_price_usd=compute_retail_price(Decimal(product.base_price_usd), margin_pct),
        sale_price_usd=placement.sale_price_usd,
        average_rating=average_rating,
        review_count=review_count,
        deal_ends_at=placement.ends_at,
    )


@router.get("/homepage", response_model=HomepageContentOut)
async def get_homepage(
    request: Request,
    lang: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> HomepageContentOut:
    locale = resolve_locale(request, current_user, lang)
    settings = await get_pricing_settings(db)
    default_commission = Decimal(settings.commission_pct)
    content = await homepage_service.get_public_homepage_content(db)
    return HomepageContentOut(
        banners=[
            BannerOut(
                # image_url is guaranteed non-None here - get_public_homepage_content
                # only returns banners with one set.
                id=b.id,
                image_url=b.image_url,
                headline=pick_localized_text(b.headline, b.translations, locale, "headline") or b.headline,
                subheadline=pick_localized_text(b.subheadline, b.translations, locale, "subheadline"),
                cta_label=pick_localized_text(b.cta_label, b.translations, locale, "cta_label"),
                cta_url=b.cta_url,
            )
            for b in content["banners"]
            if b.image_url is not None
        ],
        featured_categories=[
            CategoryTileOut(
                id=c.id,
                name=pick_localized_text(c.name, c.translations, locale, "name", fallback_category=True) or c.name,
                slug=c.slug,
                image_url=c.image_url,
            )
            for c in content["featured_categories"]
        ],
        featured_products=[
            _homepage_product_out(*row, default_commission_pct=default_commission, locale=locale)
            for row in content["featured_products"]
        ],
        deals=[
            _homepage_product_out(*row, default_commission_pct=default_commission, locale=locale)
            for row in content["deals"]
        ],
    )
