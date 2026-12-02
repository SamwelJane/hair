import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import WarehouseType


class WarehouseCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=1)
    type: WarehouseType = WarehouseType.HUB
    country: str = Field(min_length=2, max_length=2)
    city: str | None = None
    address: str | None = None


class WarehouseOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    type: WarehouseType
    country: str
    city: str | None
    address: str | None
    is_active: bool
    created_at: datetime
