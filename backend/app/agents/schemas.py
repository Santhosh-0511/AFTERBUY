from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PrepareSupportRequest(BaseModel):
    purchase_item_id: UUID
    issue_description: str = Field(min_length=5, max_length=2000)


class SupportCaseUpdateRequest(BaseModel):
    draft_message: str | None = None
    status: str | None = Field(
        default=None, pattern="^(DRAFT_READY|APPROVED|SUBMITTED|RESOLVED|CLOSED)$"
    )
    resolution: str | None = None


class SupportCaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purchase_item_id: UUID
    issue_description: str
    draft_message: str
    checklist: list
    evidence_refs: list
    status: str
    resolution: str | None
    created_at: datetime


class AgentRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_type: str
    status: str
    used_llm: bool
    execution_time_ms: int
    output_summary: dict
    created_at: datetime
