from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


LOCALES = ("en", "fr", "vi")
MAX_VIDEO_SECONDS = 90


class GuideContent(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    summary: str = Field(min_length=10, max_length=500)
    quick_title: str = Field(min_length=3, max_length=160)
    quick_answer: str = Field(min_length=10, max_length=1200)
    read_time: str = Field(default="5 min", max_length=40)
    note: str | None = Field(default=None, max_length=1000)
    hero_image: dict
    sections: list[dict] = Field(min_length=1, max_length=12)
    videos: list[dict] = Field(default_factory=list, max_length=3)

    @field_validator("hero_image")
    @classmethod
    def validate_hero_image(cls, value: dict) -> dict:
        if not value.get("url") or not value.get("alt_text"):
            raise ValueError("A real hero photo URL and descriptive alt text are required")
        if not value.get("source_url") or not value.get("license"):
            raise ValueError("Photo source and license details are required")
        return value

    @field_validator("sections")
    @classmethod
    def validate_sections(cls, value: list[dict]) -> list[dict]:
        for section in value:
            if not section.get("title") or not section.get("body"):
                raise ValueError("Each guide section needs a title and instructional text")
            for media in section.get("media", []):
                if not media.get("url") or not media.get("alt_text"):
                    raise ValueError("Section images need a URL and descriptive alt text")
        return value


class GuideWrite(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=100)
    topic: str = Field(min_length=2, max_length=80)
    translations: dict[str, dict]

    @field_validator("translations")
    @classmethod
    def require_all_locales(cls, value: dict[str, dict]) -> dict[str, dict]:
        missing = set(LOCALES) - set(value)
        if missing:
            raise ValueError(f"Guide requires translations for: {', '.join(sorted(missing))}")
        return value


class GuideOut(BaseModel):
    id: UUID
    slug: str
    topic: str
    status: str
    translations: dict
    published_translations: dict | None = None
    rejection_note: str | None = None
    submitted_at: datetime | None = None
    published_at: datetime | None = None


class GuideMediaOut(BaseModel):
    url: str
    public_id: str
    media_type: str
    duration_seconds: int | None = None


class RejectGuideIn(BaseModel):
    feedback: str = Field(min_length=5, max_length=2000)
