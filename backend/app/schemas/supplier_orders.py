import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import SupplierOrderStatus


class SupplierOrderItemOut(BaseModel):
    product_name: str
    variant_sku: str | None
    quantity: int
    length: str | None = None
    density: str | None = None
    texture: str | None = None
    color: str | None = None
    drawn_type: str | None = None
    wig_construction: str | None = None
    lace_type: str | None = None
    lace_size: str | None = None
    cap_size: str | None = None
    wig_features: list[str] = Field(default_factory=list)
    unit_payout_usd: Decimal | None = None


class SupplierOrderOut(BaseModel):
    id: uuid.UUID
    order_id: uuid.UUID
    order_number: str
    sub_order_number: str | None
    tracking_number: str | None = None
    warehouse_dropoff_address: str | None = None
    customer_name: str
    status: SupplierOrderStatus
    sent_at: datetime
    eta_days: int | None
    decline_reason: str | None
    items: list[SupplierOrderItemOut]


class UpdateSupplierOrderStatusRequest(BaseModel):
    to_status: SupplierOrderStatus
    eta_days: int | None = Field(default=None, ge=0)
    decline_reason: str | None = Field(default=None, min_length=1)


class SupplierDashboardOut(BaseModel):
    pending_orders: int
    in_production_orders: int
    ready_orders: int
    declined_orders: int
    total_payout_usd: Decimal
    on_time_rate_pct: float | None
    avg_processing_days: float | None
    active_promotions: int
    warehouse_dropoff_name: str
    warehouse_dropoff_address: str
