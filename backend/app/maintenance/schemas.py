from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MaintenanceScheduleCreate(BaseModel):
    purchase_item_id: UUID
    maintenance_type: str = Field(min_length=2, max_length=160)
    interval_days: int = Field(ge=1, le=3650)
    next_due_date: datetime
    source_reference: str | None = None


class MaintenanceScheduleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purchase_item_id: UUID
    maintenance_type: str
    interval_days: int
    next_due_date: datetime
    source_reference: str | None
    status: str
    created_at: datetime


class MaintenanceRecordCreate(BaseModel):
    purchase_item_id: UUID
    service_date: datetime
    service_type: str = Field(min_length=2, max_length=160)
    service_provider: str | None = Field(default=None, max_length=200)
    cost_minor: int = Field(ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3, pattern="^[A-Z]{3}$")
    notes: str | None = None


class MaintenanceRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purchase_item_id: UUID
    service_date: datetime
    service_type: str
    service_provider: str | None
    cost_minor: int
    currency: str
    notes: str | None
    created_at: datetime


class RepairVsReplaceRequest(BaseModel):
    repair_cost_minor: int = Field(ge=0)
    expected_life_after_repair_years: float = Field(gt=0, le=50)
    replacement_cost_minor: int = Field(gt=0)
    expected_new_product_life_years: float = Field(gt=0, le=50)
    annual_operating_diff_minor: int = Field(default=0, ge=0)
    resale_value_minor: int = Field(default=0, ge=0)
