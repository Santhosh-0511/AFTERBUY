from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PurchaseCreateRequest(BaseModel):
    product_name: str = Field(min_length=1, max_length=300)
    merchant_name: str = Field(min_length=1, max_length=200)
    total_price_minor: int = Field(ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    quantity: int = Field(default=1, ge=1)
    category: str = Field(default="general", max_length=100)
    brand: str | None = Field(default=None, max_length=120)
    model_number: str | None = Field(default=None, max_length=160)
    serial_number: str | None = Field(default=None, max_length=160)
    external_order_id: str | None = Field(default=None, max_length=160)
    invoice_number: str | None = Field(default=None, max_length=160)
    order_date: datetime | None = None
    delivery_date: datetime | None = None
    notes: str | None = None


class PurchaseUpdateRequest(BaseModel):
    product_name: str | None = Field(default=None, min_length=1, max_length=300)
    brand: str | None = Field(default=None, max_length=120)
    model_number: str | None = Field(default=None, max_length=160)
    serial_number: str | None = Field(default=None, max_length=160)
    category: str | None = Field(default=None, max_length=100)
    ownership_status: str | None = Field(
        default=None,
        pattern="^(ACTIVE|RETURNED|SOLD|DONATED|RETIRED|ARCHIVED)$",
    )
    delivery_date: datetime | None = None
    notes: str | None = None


class OrderSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    merchant_name: str
    external_order_id: str | None
    invoice_number: str | None
    order_date: datetime | None
    total_amount_minor: int
    currency: str
    status: str


class PurchaseItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID
    product_name: str
    brand: str | None
    model_number: str | None
    category: str
    quantity: int
    unit_price_minor: int
    total_price_minor: int
    currency: str
    serial_number: str | None
    delivery_date: datetime | None
    ownership_status: str
    notes: str | None
    created_at: datetime
    order: OrderSummaryOut | None = None
