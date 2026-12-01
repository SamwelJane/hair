from fastapi import Request

from app.models.identity import User

SUPPORTED_LOCALES: tuple[str, ...] = ("en", "fr", "vi")


def normalize_locale(value: str | None, fallback: str = "en") -> str:
    if not value:
        return fallback
    cleaned = value.strip().lower()
    short = cleaned.split(",")[0].split(";")[0].split("-")[0].split("_")[0].strip()
    if short in SUPPORTED_LOCALES:
        return short
    return fallback


def resolve_locale(
    request: Request | None = None,
    user: User | None = None,
    lang: str | None = None,
) -> str:
    if lang:
        normalized = normalize_locale(lang, "")
        if normalized in SUPPORTED_LOCALES:
            return normalized

    if request is not None:
        header_lang = request.headers.get("accept-language")
        if header_lang:
            for part in header_lang.split(","):
                normalized = normalize_locale(part, "")
                if normalized in SUPPORTED_LOCALES:
                    return normalized

    if user is not None and user.preferred_locale in SUPPORTED_LOCALES:
        return user.preferred_locale

    return "en"
