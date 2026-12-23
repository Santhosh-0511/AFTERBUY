from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    notification_type: str
    entity_type: str
    entity_id: UUID
    title: str
    body: str
    scheduled_at: datetime
    delivery_status: str
    delivered_at: datetime | None
    read_at: datetime | None
