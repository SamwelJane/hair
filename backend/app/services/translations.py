from __future__ import annotations

from app.core.locale import normalize_locale

_CATEGORY_TRANSLATIONS: dict[str, dict[str, str]] = {
    "bone straight": {"fr": "Lisse Raide (Bone Straight)", "vi": "Tóc Thẳng Bóng (Bone Straight)"},
    "body wave": {"fr": "Ondulé Souple (Body Wave)", "vi": "Tóc Gợn Sóng Lơi (Body Wave)"},
    "deep wave": {"fr": "Ondulation Profonde (Deep Wave)", "vi": "Tóc Sóng Nước Sâu (Deep Wave)"},
    "water wave": {"fr": "Vagues d'Eau (Water Wave)", "vi": "Tóc Sóng Nước (Water Wave)"},
    "kinky curly": {"fr": "Bouclé Afro (Kinky Curly)", "vi": "Tóc Xoăn Xù (Kinky Curly)"},
    "loose wave": {"fr": "Ondulé Naturel (Loose Wave)", "vi": "Tóc Xoăn Nhẹ Tự Nhiên"},
    "closures & frontals": {"fr": "Closures & Frontales", "vi": "Closure & Frontal Ren"},
    "hd lace wigs": {"fr": "Perruques HD Lace", "vi": "Tóc Giả Nguyên Đầu HD Lace"},
    "bulk braiding hair": {"fr": "Mèches en Vrac pour Tresses", "vi": "Tóc Vê Không Dệt (Bulk Hair)"},
    "raw vietnamese bundles": {"fr": "Boules Brutes du Vietnam", "vi": "Tóc Thô Việt Nam Nguyên Chất"},
    "tape-in & keratin": {"fr": "Extensions Adhésives & Kératine", "vi": "Tóc Kẹp & Nối Sáp Keratin"},
    "wigs": {"fr": "Perruques", "vi": "Tóc Giả"},
    "wefts & bundles": {"fr": "Tissages & Boules", "vi": "Tóc Dệt & Tóc Bó"},
}

_PHRASE_REPLACEMENTS: dict[str, dict[str, str]] = {
    "fr": {
        "Vietnam": "Vietnam",
        "Raw Hair": "Cheveux Bruts",
        "Double Drawn": "Double Trame (Double Drawn)",
        "Super Double Drawn": "Super Double Drawn",
        "Single Drawn": "Single Drawn",
        "Bundles": "Boules",
        "Closure": "Closure",
        "Frontal": "Frontal",
        "HD Lace": "Dentelle HD",
        "Virgin Hair": "Cheveux Vierges",
    },
    "vi": {
        "Raw Hair": "Tóc Thô Nguyên Bản",
        "Double Drawn": "Tóc Dày Đuôi (Double Drawn)",
        "Super Double Drawn": "Tóc Siêu Dày Đuôi",
        "Single Drawn": "Tóc Một Tầng",
        "Bundles": "Bó Tóc",
        "Closure": "Mái Ren Closure",
        "Frontal": "Ren Trán Frontal",
        "HD Lace": "Ren Siêu Mỏng HD",
        "Virgin Hair": "Tóc Nguyên Thủy",
    },
}


def pick_localized_text(
    default_value: str | None,
    translations: dict | None,
    locale: str,
    field: str,
    *,
    fallback_category: bool = False,
) -> str | None:
    if default_value is None:
        return None
    target_locale = normalize_locale(locale)
    if target_locale == "en":
        if isinstance(translations, dict):
            en_map = translations.get("en")
            if isinstance(en_map, dict) and en_map.get(field):
                return str(en_map[field])
        return default_value

    if isinstance(translations, dict):
        lang_map = translations.get(target_locale)
        if isinstance(lang_map, dict) and lang_map.get(field):
            return str(lang_map[field])

    if fallback_category:
        cat_match = _CATEGORY_TRANSLATIONS.get(default_value.strip().lower(), {}).get(target_locale)
        if cat_match:
            return cat_match

    # Light domain gloss for un-translated titles/headlines when needed
    if field in ("name", "headline") and target_locale in _PHRASE_REPLACEMENTS:
        out = default_value
        for src, dst in _PHRASE_REPLACEMENTS[target_locale].items():
            if src in out:
                out = out.replace(src, dst)
        return out

    return default_value
