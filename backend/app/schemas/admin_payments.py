import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.models.enums import PaymentProviderType, PaymentStatus


class AdminPaymentListItemOut(BaseModel):
    id: uuid.UUID
    order_number: str
    customer_email: str
    shipping_country: str = "KE"
    provider: PaymentProviderType
    status: PaymentStatus
    amount_kes: Decimal
    currency_code: str = "KES"
    amount_local: Decimal | None = None
    provider_ref: str | None
    provider_receipt_number: str | None = None
    proof_of_payment_url: str | None = None
    confirmed_by_name: str | None
    created_at: datetime


class AdminPaymentsOut(BaseModel):
    pending_bank_transfers: list[AdminPaymentListItemOut]
    mpesa_payments: list[AdminPaymentListItemOut]
    resolved_bank_transfers: list[AdminPaymentListItemOut]
