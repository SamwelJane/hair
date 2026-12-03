import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import (
    ExternalShipmentStatus,
    PackageCondition,
    PackageQCStatus,
    PackageStatus,
)


class ExternalShipmentCreateRequest(BaseModel):
    customer_name: str = Field(min_length=1)
    customer_phone: str = Field(min_length=7)
    customer_email: str | None = None
    destination_country_code: str = Field(default="KE", min_length=2, max_length=2)
    supplier_reference: str | None = None
    notes: str | None = None
    weight_grams: int | None = Field(default=None, gt=0)
    length_cm: Decimal | None = None
    width_cm: Decimal | None = None
    height_cm: Decimal | None = None


class ExternalShipmentOut(BaseModel):
    id: uuid.UUID
    tracking_number: str
    customer_name: str
    customer_phone: str
    customer_email: str | None
    destination_country_code: str = "KE"
    supplier_reference: str | None
    notes: str | None
    privacy_restricted: bool = False
    status: ExternalShipmentStatus
    created_at: datetime


class ExternalShipmentListOut(BaseModel):
    external_shipments: list[ExternalShipmentOut]
    total: int
    page: int
    page_size: int


class PackageReceiveRequest(BaseModel):
    tracking_number: str = Field(min_length=1)
    supplier_order_id: uuid.UUID | None = None
    weight_grams: int | None = Field(default=None, gt=0)
    condition: PackageCondition | None = None
    notes: str | None = None


class HairProductQCChecklist(BaseModel):
    product_matches_order: bool
    hair_length_matches: bool
    texture_and_color_match: bool
    weft_or_lace_condition_ok: bool
    no_excessive_shedding: bool
    no_strong_odor: bool
    packaging_intact: bool
    weight_within_tolerance: bool


class PackageQCRequest(BaseModel):
    qc_status: PackageQCStatus
    condition: PackageCondition | None = None
    notes: str | None = None
    checklist: HairProductQCChecklist | None = None


class PackageWeighRequest(BaseModel):
    """Warehouse staff record package weight in grams, with optional box dimensions for volume CBM."""

    weight_grams: int = Field(gt=0)
    length_cm: Decimal | None = Field(default=None, gt=0)
    width_cm: Decimal | None = Field(default=None, gt=0)
    height_cm: Decimal | None = Field(default=None, gt=0)


class PackageDeliverRequest(BaseModel):
    recipient_name: str | None = None
    delivery_method: str | None = None
    notes: str | None = None


class PackageOut(BaseModel):
    id: uuid.UUID
    package_code: str
    order_id: uuid.UUID | None
    external_shipment_id: uuid.UUID | None
    supplier_order_id: uuid.UUID | None
    tracking_number: str
    status: PackageStatus
    qc_status: PackageQCStatus
    qc_checklist: dict[str, bool] | None = None
    condition: PackageCondition | None
    weight_grams: int | None
    weight_kg: Decimal | None
    length_cm: Decimal | None = None
    width_cm: Decimal | None = None
    height_cm: Decimal | None = None
    volume_cbm: Decimal | None = None
    photo_urls: list[str] | None
    location_code: str | None
    destination_country_code: str = "KE"
    notes: str | None
    received_at: datetime | None
    label_printed_at: datetime | None
    label_reprint_count: int
    created_at: datetime


class PackageListOut(BaseModel):
    packages: list[PackageOut]
    total: int
    page: int
    page_size: int


class PackageLabelOut(BaseModel):
    package_id: uuid.UUID
    package_code: str
    tracking_number: str
    masked_customer_name: str
    destination: str
    weight_grams: int | None
    qr_url: str
    printed_at: datetime
    reprint_count: int


class WarehouseDashboardOut(BaseModel):
    received_today: int
    pending_qc: int
    pending_weighing: int
    pending_labeling: int
    ready_for_consolidation: int
    consolidated: int
    active_consolidations: int
    exceptions: int
    damaged: int
