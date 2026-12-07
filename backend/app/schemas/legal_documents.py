from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import AnyHttpUrl, BaseModel, Field, field_validator

LegalDocumentType = Literal["privacy", "terms"]
LegalLocale = Literal["en", "fr", "vi"]
LEGAL_LOCALES = ("en", "fr", "vi")


class LegalSection(BaseModel):
    heading: str = Field(min_length=2, max_length=180)
    paragraphs: list[str] = Field(default_factory=list, max_length=20)
    bullets: list[str] = Field(default_factory=list, max_length=30)

    @field_validator("paragraphs", "bullets")
    @classmethod
    def reject_blank_entries(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("Legal text entries cannot be blank")
        return [value.strip() for value in values]


class LegalTranslation(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    summary: str = Field(min_length=5, max_length=600)
    sections: list[LegalSection] = Field(min_length=1, max_length=30)


class LegalSourceReference(BaseModel):
    label: str = Field(min_length=2, max_length=240)
    url: AnyHttpUrl

    @field_validator("url")
    @classmethod
    def require_https(cls, value: AnyHttpUrl) -> AnyHttpUrl:
        if value.scheme != "https":
            raise ValueError("Legal source URLs must use HTTPS")
        return value


class LegalDocumentWrite(BaseModel):
    document_type: LegalDocumentType
    country_code: str = Field(min_length=2, max_length=16)
    translations: dict[str, dict]
    source_references: list[LegalSourceReference] = Field(default_factory=list, max_length=20)
    effective_date: date | None = None

    @field_validator("country_code")
    @classmethod
    def normalize_country_code(cls, value: str) -> str:
        normalized = value.strip().upper()
        if normalized != "GLOBAL" and (len(normalized) != 2 or not normalized.isalpha()):
            raise ValueError("Use a two-letter country code or GLOBAL")
        return normalized

    @field_validator("translations")
    @classmethod
    def validate_locale_keys(cls, value: dict[str, dict]) -> dict[str, dict]:
        unknown = set(value) - set(LEGAL_LOCALES)
        if unknown:
            raise ValueError(f"Unsupported legal language: {', '.join(sorted(unknown))}")
        return value


class LegalPublishConfirmation(BaseModel):
    review_confirmed: bool


class LegalDocumentOut(BaseModel):
    id: UUID
    document_type: LegalDocumentType
    country_code: str
    version: int
    status: str
    translations: dict[str, dict]
    source_references: list[dict]
    effective_date: date | None
    created_at: datetime
    updated_at: datetime
    published_at: datetime | None


class LegalMarketOut(BaseModel):
    country_code: str
    country_name: str


class LegalDocumentPublicOut(BaseModel):
    document_type: LegalDocumentType
    requested_country_code: str
    country_code: str
    country_name: str
    is_global_fallback: bool
    locale: LegalLocale
    version: int
    effective_date: date | None
    published_at: datetime
    translation: LegalTranslation
    source_references: list[LegalSourceReference]
