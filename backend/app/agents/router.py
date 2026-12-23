from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.models import AgentRun
from app.agents.schemas import (
    AgentRunOut,
    PrepareSupportRequest,
    SupportCaseOut,
    SupportCaseUpdateRequest,
)
from app.agents.service import list_support_cases, prepare_support_case, update_support_case
from app.auth.dependencies import get_current_user
from app.core.database import get_db
from app.users.models import User

router = APIRouter(tags=["agents-support"])


@router.get("/support/cases", response_model=list[SupportCaseOut])
async def get_support_cases(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_support_cases(db, current_user)


@router.post(
    "/agents/prepare-support-request",
    response_model=SupportCaseOut,
    status_code=status.HTTP_201_CREATED,
)
async def prepare_support(
    payload: PrepareSupportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await prepare_support_case(db, current_user, payload)


@router.patch("/support/cases/{case_id}", response_model=SupportCaseOut)
async def patch_support_case(
    case_id: UUID,
    payload: SupportCaseUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_support_case(db, current_user, case_id, payload)


@router.get("/agents/runs", response_model=list[AgentRunOut])
async def get_agent_runs(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AgentRun)
        .where(AgentRun.user_id == current_user.id)
        .order_by(AgentRun.created_at.desc())
        .limit(50)
    )
    return list(result.scalars().all())
