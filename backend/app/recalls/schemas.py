from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RecallNoticeInput(BaseModel):
    brand: str = Field(min_length=1, max_length=120)
    model_number: str | None = Field(default=None, max_length=160)
    recall_title: str = Field(min_length=3, max_length=300)
    official_url: str | None = Field(default=None, max_length=500)
    notes: str | None = None


class RecallStatusUpdate(BaseModel):
    status: str = Field(pattern="^(OPEN|ACKNOWLEDGED|RESOLVED)$")


class RecallAlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purchase_item_id: UUID
    brand: str
    model_number: str | None
    recall_title: str
    official_url: str | None
    match_confidence: str
    status: str
    notes: str | None
    created_at: datetime
