from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PolicyRuleCreate(BaseModel):
    rule_type: str = Field(default="return_window", max_length=40)
    window_days: int = Field(ge=0, le=365)
    deadline_from: str = Field(default="delivery_date", pattern="^(delivery_date|order_date)$")
    replacement_allowed: bool = True
    refund_allowed: bool = True
    exceptions: list[str] = Field(default_factory=list)
    source_reference: str | None = None


class PolicyCreateRequest(BaseModel):
    merchant_name: str = Field(min_length=1, max_length=200)
    policy_type: str = Field(default="return", pattern="^(return|replacement|warranty)$")
    product_category: str = Field(default="general", max_length=100)
    source_url: str | None = None
    raw_text: str | None = None
    rule: PolicyRuleCreate


class PolicyRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    rule_type: str
    structured_rule: dict
    source_reference: str | None
    validation_status: str


class PolicyUpdateRequest(BaseModel):
    merchant_name: str | None = Field(default=None, min_length=1, max_length=200)
    product_category: str | None = Field(default=None, max_length=100)
    window_days: int | None = Field(default=None, ge=0, le=365)


class PolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    merchant_name: str
    policy_type: str
    product_category: str
    source_url: str | None
    verification_status: str
    created_at: datetime
    rules: list[PolicyRuleOut] = []


class WarrantyCreateRequest(BaseModel):
    purchase_item_id: UUID
    provider: str = Field(min_length=1, max_length=200)
    warranty_type: str = Field(default="manufacturer", pattern="^(manufacturer|seller|extended)$")
    start_date: datetime
    end_date: datetime
    coverage: list[str] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    source_reference: str | None = None

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class WarrantyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purchase_item_id: UUID
    provider: str
    warranty_type: str
    start_date: datetime
    end_date: datetime
    coverage: list
    exclusions: list
    source_reference: str | None
    verification_status: str
    created_at: datetime


class ReturnCreateRequest(BaseModel):
    purchase_item_id: UUID
    requested_quantity: int = Field(default=1, ge=1)
    reason: str = Field(min_length=3, max_length=1000)


class ReturnUpdateRequest(BaseModel):
    status: str = Field(
        pattern="^(REQUESTED|APPROVED|PICKUP_PENDING|RETURNED|COMPLETED|REJECTED|CANCELLED|EXCHANGE_REQUESTED)$"
    )


class ReturnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purchase_item_id: UUID
    requested_quantity: int
    request_date: datetime
    reason: str
    status: str
    deadline: datetime | None
    created_at: datetime
