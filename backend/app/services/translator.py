"""Trilingual EN <-> FR <-> VI translation service for chat messages.

Uses Gemini Flash when GEMINI_API_KEY is configured, and falls back smoothly
to a fast offline hair-trade & logistics phrasebook/glossary translator when
offline or running tests, while strictly preserving prices, SKUs, order codes,
tracking numbers, and hair measurements.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.locale import SUPPORTED_LOCALES, normalize_locale

logger = logging.getLogger(__name__)

_VI_CHARS_RE = re.compile(r"[ăâđêôơưĂÂĐÊÔƠƯàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]")
_FR_CHARS_RE = re.compile(r"[àâæçéèêëîïôœùûüÿÀÂÆÇÉÈÊËÎÏÔŒÙÛÜŸ]")
_PROTECTED_TOKEN_RE = re.compile(
    r"(?:ORD-[A-Z]{2}-\d{8}-[A-Z0-9]+|VN[A-Z]{2}-(?:EXT-)?[A-Z0-9-]+|SHP-[A-Z0-9-]+|\$\s?\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s?(?:USD|KES|XAF|XOF|GHS|GNF|ZAR|CDF|FCFA|CFA|KSh|GH₵|kg|g|cm|\"|inch|inches))",
    re.IGNORECASE,
)

_VI_WORDS = {
    "chao",
    "xin",
    "toi",
    "ban",
    "toc",
    "gia",
    "bao",
    "nhieu",
    "don",
    "hang",
    "kho",
    "xuong",
    "giam",
    "duoc",
    "khong",
    "cam",
    "on",
    "gui",
    "ngay",
    "tuan",
}

_FR_WORDS = {
    "bonjour",
    "merci",
    "prix",
    "cheveux",
    "commande",
    "livraison",
    "combien",
    "puis",
    "vous",
    "nous",
    "avec",
    "pour",
    "sans",
    "reduction",
    "remise",
    "usine",
    "colis",
    "paiement",
    "cameroun",
    "senegal",
    "ghana",
    "guinee",
    "gabon",
}

# Common hair sourcing & logistics phrases (case-insensitive substring replacements)
_PHRASEBOOK: list[tuple[str, str, str]] = [
    ("hello", "bonjour", "xin chào"),
    ("good morning", "bonjour", "chào buổi sáng"),
    ("thank you", "merci beaucoup", "cảm ơn rất nhiều"),
    ("thanks", "merci", "cảm ơn"),
    ("how much is", "combien coûte", "giá bao nhiêu cho"),
    ("how much", "combien", "bao nhiêu"),
    ("best price", "meilleur prix", "giá tốt nhất"),
    ("wholesale price", "prix de gros", "giá sỉ"),
    ("discount", "remise", "giảm giá"),
    ("minimum order quantity", "quantité minimale de commande", "số lượng đặt tối thiểu"),
    ("processing time", "délai de fabrication", "thời gian sản xuất"),
    ("shipping cost", "frais d'expédition", "phí vận chuyển"),
    ("tracking number", "numéro de suivi", "mã vận đơn"),
    ("payment confirmed", "paiement confirmé", "đã xác nhận thanh toán"),
    ("ready for pickup", "prêt pour l'enlèvement", "sẵn sàng giao nhận"),
    ("warehouse", "entrepôt", "kho hàng"),
    ("customs clearance", "dédouanement", "thông quan"),
    ("in stock", "en stock", "còn hàng sẵn"),
    ("made to order", "fabriqué sur commande", "làm theo đơn đặt hàng"),
    ("raw vietnamese hair", "cheveux bruts vietnamiens", "tóc thô Việt Nam"),
    ("super double drawn", "super double drawn", "tóc siêu dày đuôi"),
    ("double drawn", "double drawn", "tóc dày đuôi"),
    ("bone straight", "lisse raide (bone straight)", "tóc thẳng bóng"),
    ("body wave", "ondulé souple (body wave)", "tóc sóng lơi"),
    ("deep wave", "ondulation profonde (deep wave)", "tóc sóng nước sâu"),
    ("kinky curly", "bouclé afro (kinky curly)", "tóc xoăn xù"),
    ("hd lace", "dentelle HD", "ren siêu mỏng HD"),
    ("bundles", "boules", "bó tóc"),
    ("wig", "perruque", "tóc giả"),
    ("closure", "closure", "mái ren closure"),
    ("frontal", "frontal", "ren trán frontal"),
    ("can you give", "pouvez-vous accorder", "bạn có thể cho"),
    ("please confirm", "veuillez confirmer", "vui lòng xác nhận"),
    ("we can offer", "nous pouvons proposer", "chúng tôi có thể báo giá"),
    ("ships from vietnam", "expédié depuis le Vietnam", "gửi từ Việt Nam"),
    ("business days", "jours ouvrables", "ngày làm việc"),
    ("order", "commande", "đơn hàng"),
    ("price", "prix", "giá"),
    ("quality", "qualité", "chất lượng"),
    ("length", "longueur", "độ dài"),
    ("color", "couleur", "màu sắc"),
    ("grams", "grammes", "gram"),
    ("yes", "oui", "có"),
    ("please", "s'il vous plaît", "vui lòng"),
]


def detect_language(text: str, hint: str | None = None) -> str:
    if _VI_CHARS_RE.search(text):
        return "vi"
    lowered_tokens = set(re.findall(r"[a-zA-ZÀ-ÿ]+", text.lower()))
    if _FR_CHARS_RE.search(text) or len(lowered_tokens & _FR_WORDS) >= 1:
        return "fr"
    if len(lowered_tokens & _VI_WORDS) >= 2:
        return "vi"
    if hint in SUPPORTED_LOCALES:
        return hint
    return "en"


def _mask_tokens(text: str) -> tuple[str, dict[str, str]]:
    tokens: dict[str, str] = {}

    def _repl(match: re.Match[str]) -> str:
        key = f"__TOK_{len(tokens)}__"
        tokens[key] = match.group(0)
        return key

    return _PROTECTED_TOKEN_RE.sub(_repl, text), tokens


def _unmask_tokens(text: str, tokens: dict[str, str]) -> str:
    out = text
    for key, original in tokens.items():
        out = out.replace(key, original)
    return out


def _offline_translate(text: str, source_locale: str, target_locale: str) -> str:
    if source_locale == target_locale:
        return text

    idx_by_lang = {"en": 0, "fr": 1, "vi": 2}
    src_idx = idx_by_lang[source_locale]
    dst_idx = idx_by_lang[target_locale]

    masked, tokens = _mask_tokens(text)
    translated = masked
    changed = False

    # Sort longer phrases first so multi-word terms take precedence over single words
    sorted_entries = sorted(_PHRASEBOOK, key=lambda row: len(row[src_idx]), reverse=True)
    for row in sorted_entries:
        src_phrase = row[src_idx]
        dst_phrase = row[dst_idx]
        if not src_phrase or not dst_phrase:
            continue
        pattern = re.compile(rf"(?<!\w){re.escape(src_phrase)}(?!\w)", re.IGNORECASE)
        if pattern.search(translated):
            translated = pattern.sub(dst_phrase, translated)
            changed = True

    restored = _unmask_tokens(translated, tokens)
    if not changed:
        prefix = {"en": "[EN]", "fr": "[FR]", "vi": "[VI]"}.get(target_locale, "")
        return f"{prefix} {restored}" if source_locale != target_locale else restored
    return restored


async def _translate_with_gemini(text: str, source_locale: str, api_key: str) -> dict[str, str] | None:
    prompt = (
        "Translate this hair wholesale sourcing/logistics chat message into English (en), French (fr), "
        "and Vietnamese (vi). Keep exact numbers, prices, currencies, tracking codes, order IDs, "
        "and hair measurements untouched. Keep technical hair terms accurate "
        "(Raw Vietnamese, Bone Straight, Double Drawn, HD Lace, Closure, Frontal, MOQ). "
        "Return ONLY valid JSON with keys 'en', 'fr', 'vi'.\n"
        f"Source locale: {source_locale}\n"
        f"Message: {text}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
    payload: dict[str, Any] = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code != 200:
                return None
            data = resp.json()
            raw = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(raw)
            if all(k in parsed and isinstance(parsed[k], str) and parsed[k].strip() for k in SUPPORTED_LOCALES):
                result = {k: parsed[k].strip() for k in SUPPORTED_LOCALES}
                result[source_locale] = text
                return result
    except Exception as exc:  # noqa: BLE001 - fall back to offline phrasebook smoothly
        logger.warning("Gemini translation failed, falling back to offline translator: %s", exc)
    return None


async def translate_message_text(
    text: str,
    *,
    source_locale: str | None = None,
    locale_hint: str | None = None,
) -> tuple[str, dict[str, str], str]:
    """Returns (detected_source_locale, {en, fr, vi}, translation_status)."""
    cleaned = text.strip()
    detected = (
        normalize_locale(source_locale, "")
        if source_locale and normalize_locale(source_locale, "") in SUPPORTED_LOCALES
        else detect_language(cleaned, hint=locale_hint)
    )

    settings = get_settings()
    if settings.gemini_api_key:
        ai_translations = await _translate_with_gemini(cleaned, detected, settings.gemini_api_key)
        if ai_translations is not None:
            return detected, ai_translations, "COMPLETE"

    fallback_map = {
        lang: cleaned if lang == detected else _offline_translate(cleaned, detected, lang)
        for lang in SUPPORTED_LOCALES
    }
    return detected, fallback_map, "FALLBACK"
