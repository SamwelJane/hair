import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from app.models.chat import ChatThreadStatus, ChatThreadType, ChatTranslationStatus


class CreateChatThreadRequest(BaseModel):
    thread_type: ChatThreadType = ChatThreadType.PRODUCT_NEGOTIATION
    product_id: uuid.UUID | None = None
    order_id: uuid.UUID | None = None
    country_code: str = Field(default="KE", min_length=2, max_length=2)
    subject: str | None = Field(default=None, max_length=200)
    initial_message: str | None = Field(default=None, max_length=4000)
    source_language: Literal["en", "fr", "vi"] | None = None


class SendChatMessageRequest(BaseModel):
    body: str = Field(min_length=1, max_length=4000)
    source_language: Literal["en", "fr", "vi"] | None = None
    quoted_unit_price_usd: Decimal | None = Field(default=None, gt=0)
    quoted_moq: int | None = Field(default=None, ge=1, le=10000)


class ChatMessageOut(BaseModel):
    id: uuid.UUID
    thread_id: uuid.UUID
    sender_id: uuid.UUID
    sender_role: str
    sender_alias: str
    is_mine: bool
    source_language: str
    original_text: str
    translated_text: str
    translations: dict[str, str]
    translation_status: ChatTranslationStatus
    quoted_unit_price_usd: Decimal | None = None
    quoted_moq: int | None = None
    attachment_url: str | None = None
    created_at: datetime


class ChatThreadOut(BaseModel):
    id: uuid.UUID
    thread_type: ChatThreadType
    status: ChatThreadStatus
    country_code: str
    subject: str
    product_id: uuid.UUID | None = None
    product_name: str | None = None
    order_id: uuid.UUID | None = None
    order_number: str | None = None
    counterpart_alias: str
    message_count: int = 0
    last_message_preview: str | None = None
    last_message_at: datetime
    created_at: datetime


class ChatThreadDetailOut(BaseModel):
    thread: ChatThreadOut
    messages: list[ChatMessageOut]
