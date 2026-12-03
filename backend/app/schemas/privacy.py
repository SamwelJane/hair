import uuid
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class DataSubjectRequestOut(BaseModel):
    id: uuid.UUID
    subject_type: Literal["account", "external_shipment"]
    user_id: uuid.UUID | None
    user_email: str | None
    user_name: str | None
    external_shipment_tracking_number: str | None
    status: Literal["PENDING", "RETAINED", "FULFILLED"]
    requested_at: datetime
    verified_at: datetime | None
    reviewed_at: datetime | None
    resolution_note: str | None
    review_again_at: datetime | None
    media_cleanup_pending: bool
    processor_cleanup_pending: bool


class ResolveDataSubjectRequest(BaseModel):
    decision: Literal["retain", "fulfill"]
    resolution_note: str = Field(min_length=10, max_length=2000)
    review_again_at: datetime | None = None

    @field_validator("review_again_at")
    @classmethod
    def normalize_review_date(cls, value: datetime | None) -> datetime | None:
        return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value

    @model_validator(mode="after")
    def require_follow_up_when_retaining(self) -> "ResolveDataSubjectRequest":
        if self.decision == "retain" and self.review_again_at is None:
            raise ValueError("A follow-up review date is required when retaining personal data.")
        return self


class ExternalShipmentErasureStart(BaseModel):
    tracking_number: str = Field(min_length=3, max_length=64)
    contact: str = Field(min_length=3, max_length=254)


class ExternalShipmentErasureStartOut(BaseModel):
    verification_id: uuid.UUID
    message: str


class ExternalShipmentErasureVerify(BaseModel):
    verification_id: uuid.UUID
    code: str = Field(pattern=r"^\d{8}$")


class ExternalShipmentErasureVerifyOut(BaseModel):
    message: str


class CompleteProcessorCleanup(BaseModel):
    note: str = Field(min_length=10, max_length=1000)
