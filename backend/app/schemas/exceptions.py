import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.enums import OpsExceptionSeverity, OpsExceptionStatus, OpsExceptionType


class OpsExceptionDetailOut(BaseModel):
    id: uuid.UUID
    type: OpsExceptionType
    severity: OpsExceptionSeverity
    entity_type: str
    entity_id: str
    description: str | None
    owner_id: uuid.UUID | None
    owner_name: str | None = None
    status: OpsExceptionStatus
    resolution: str | None
    resolved_at: datetime | None
    created_at: datetime


class OpsExceptionListOut(BaseModel):
    items: list[OpsExceptionDetailOut]
    total: int
    page: int
    page_size: int


class AssignExceptionRequest(BaseModel):
    owner_id: uuid.UUID | None = None


class ResolveExceptionRequest(BaseModel):
    resolution: str = Field(min_length=1)
    recovery_action: Literal["NONE", "REOPEN_PACKAGE", "APPROVE_WEIGHT", "CLOSE_ONLY"] = "NONE"
