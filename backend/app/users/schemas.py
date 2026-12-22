from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserPreferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    notification_preferences: dict
    reminder_preferences: dict
    privacy_preferences: dict
    updated_at: datetime


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    display_name: str
    is_email_verified: bool
    is_active: bool
    timezone: str
    preferred_currency: str
    created_at: datetime
    preferences: UserPreferenceOut | None = None


class UserUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    preferred_currency: str | None = Field(
        default=None, min_length=3, max_length=3, pattern="^[A-Z]{3}$"
    )


class UserPreferenceUpdateRequest(BaseModel):
    notification_preferences: dict | None = None
    reminder_preferences: dict | None = None
    privacy_preferences: dict | None = None
