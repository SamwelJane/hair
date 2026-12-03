import uuid
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.enums import UserRole


class CreateUserRequest(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1)
    role: UserRole = UserRole.STAFF
    password: str = Field(min_length=8, max_length=128)
    assigned_country_code: str | None = Field(default=None, min_length=2, max_length=2)
    preferred_locale: Literal["en", "fr", "vi"] = "en"


class AdminUserOut(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    role: UserRole
    is_active: bool
    assigned_country_code: str | None = None
    preferred_locale: str = "en"
    preferred_country_code: str = "KE"
    mfa_enabled: bool = False


class ResetMfaRequest(BaseModel):
    reason: str = Field(min_length=10, max_length=500)

    @field_validator("reason")
    @classmethod
    def trim_and_validate_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 10:
            raise ValueError("Provide at least 10 non-whitespace characters.")
        return normalized
