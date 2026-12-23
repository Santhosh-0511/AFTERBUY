from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentExtractionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    extracted_fields: dict
    confidence_scores: dict
    extraction_version: str
    validation_status: str
    created_at: datetime


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_type: str
    original_filename: str
    file_hash: str
    mime_type: str
    file_size_bytes: int
    extraction_status: str
    duplicate_of_id: UUID | None
    created_at: datetime
    extractions: list[DocumentExtractionOut] = []


class ConfirmExtractionRequest(BaseModel):
    product_name: str = Field(min_length=1, max_length=300)
    merchant_name: str = Field(min_length=1, max_length=200)
    total_amount_minor: int = Field(ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    external_order_id: str | None = Field(default=None, max_length=160)
    invoice_number: str | None = Field(default=None, max_length=160)
    order_date: datetime | None = None
    delivery_date: datetime | None = None
    category: str = Field(default="general", max_length=100)
    brand: str | None = Field(default=None, max_length=120)
    model_number: str | None = Field(default=None, max_length=160)
    quantity: int = Field(default=1, ge=1)
