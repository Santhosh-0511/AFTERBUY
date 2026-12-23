from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RefundCreateRequest(BaseModel):
    merchant_name: str = Field(min_length=1, max_length=200)
    expected_amount_minor: int = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    initiation_date: datetime | None = None
    expected_settlement_date: datetime | None = None
    external_reference: str | None = Field(default=None, max_length=160)
    payment_method: str | None = Field(default=None, max_length=80)
    order_id: UUID | None = None
    return_id: UUID | None = None


class RefundOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    merchant_name: str
    expected_amount_minor: int
    currency: str
    initiation_date: datetime
    expected_settlement_date: datetime | None
    external_reference: str | None
    payment_method: str | None
    status: str
    created_at: datetime


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    amount_minor: int
    currency: str
    transaction_date: datetime
    direction: str
    merchant_description: str
    reference: str | None
    created_at: datetime


class RefundMatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    refund_id: UUID
    transaction_id: UUID
    matched_amount_minor: int
    confidence_score: float
    matching_method: str
    verification_status: str
    created_at: datetime


class ConfirmMatchRequest(BaseModel):
    match_id: UUID
    approve: bool = True
