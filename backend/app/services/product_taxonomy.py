import re
import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalog import Category
from app.models.enums import HairCategory

_LENGTH_RE = re.compile(r"\d+")

# Suppliers don't see the legacy Category picker (superseded by hair_category
# as the real classification) - derive/auto-create the matching Category row
# instead so Product.category_id (still required by the schema) stays
# populated without exposing that tree to them.
_CATEGORY_BY_HAIR_CATEGORY: dict[HairCategory, tuple[str, str]] = {
    HairCategory.BULK_HAIR: ("bundles", "Hair Bundles"),
    HairCategory.EXTENSION: ("extensions", "Extensions"),
    HairCategory.WIG: ("wigs", "Wigs"),
    HairCategory.CLOSURE: ("closures", "Closures"),
    HairCategory.FRONTAL: ("frontals", "Frontals"),
    HairCategory.MACHINE_WEFT: ("machine-wefts", "Machine Wefts"),
    HairCategory.ACCESSORY: ("accessories", "Hair Accessories"),
    HairCategory.HAIR_CARE: ("hair-care", "Hair Care"),
    HairCategory.LACE_ADHESIVE: ("lace-adhesives", "Lace Adhesives & Melt"),
}

STANDARD_TEXTURE_PATTERNS: list[str] = [
    "Bone Straight",
    "Natural Straight",
    "Yaki / Kinky Straight",
    "Body Wave",
    "Deep Wave",
    "Water Wave",
    "Loose Wave",
    "Natural Wave",
    "Kinky Curly",
    "Burmese Curly",
    "Jerry Curl",
    "Afro Kinky",
    "Pixie Curl",
]

STANDARD_PARTING_STYLES: list[str] = ["Free Part", "Middle Part", "Side Part", "T-Part"]

STANDARD_HAIR_COLORS: list[tuple[str, str]] = [
    ("1B Natural Black", "#181414"),
    ("Natural Black", "#1c1817"),
    ("#2 Darkest Brown", "#2c1e18"),
    ("#4 Medium Brown", "#4c3222"),
    ("#27 Honey Blonde", "#b88446"),
    ("#613 Platinum Blonde", "#f1dfad"),
    ("P4/27 Piano Highlights", "#855930"),
    ("T1B/30 Auburn Ombre", "#5e2b1d"),
]

STANDARD_HAIR_LENGTHS: list[tuple[int, int]] = [
    (8, 20),
    (10, 25),
    (12, 30),
    (14, 35),
    (16, 40),
    (18, 45),
    (20, 50),
    (22, 55),
    (24, 60),
    (26, 65),
    (28, 70),
    (30, 75),
]


def slugify(name: str) -> str:
    slug = name.lower().strip()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")


def parse_wig_features(raw: str | None) -> list[str]:
    """Splits a comma-separated "Elastic band, Combs, Adjustable straps"
    input into a clean string list."""
    if not raw:
        return []
    return [s.strip() for s in raw.split(",") if s.strip()]


def parse_length_inches(raw: str | None) -> int | None:
    """Extracts the leading number from a length string like "24 inches" ->
    24, or None if none found."""
    if not raw:
        return None
    match = _LENGTH_RE.search(raw)
    return int(match.group()) if match else None


async def resolve_category_id_for_hair_category(db: AsyncSession, hair_category: HairCategory) -> uuid.UUID:
    slug, name = _CATEGORY_BY_HAIR_CATEGORY[hair_category]
    existing = await db.scalar(select(Category).where(Category.slug == slug))
    if existing is not None:
        return existing.id

    stmt = insert(Category).values(name=name, slug=slug).on_conflict_do_nothing(index_elements=["slug"])
    await db.execute(stmt)
    await db.commit()
    category = await db.scalar(select(Category).where(Category.slug == slug))
    assert category is not None
    return category.id
