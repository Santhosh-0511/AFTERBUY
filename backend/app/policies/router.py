from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.database import get_db
from app.policies.schemas import (
    PolicyCreateRequest,
    PolicyOut,
    PolicyUpdateRequest,
    ReturnCreateRequest,
    ReturnOut,
    ReturnUpdateRequest,
    WarrantyCreateRequest,
    WarrantyOut,
)
from app.policies.service import (
    check_purchase_return_eligibility,
    create_policy,
    create_return_request,
    create_warranty,
    delete_policy,
    list_policies,
    list_returns,
    list_warranties,
    update_policy,
    update_return_status,
)
from app.users.models import User

router = APIRouter(tags=["policies-warranties-returns"])


@router.get("/policies", response_model=list[PolicyOut])
async def get_policies(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_policies(db, current_user)


@router.post("/policies", response_model=PolicyOut, status_code=status.HTTP_201_CREATED)
async def add_policy(
    payload: PolicyCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await create_policy(db, current_user, payload)


@router.patch("/policies/{policy_id}", response_model=PolicyOut)
async def patch_policy(
    policy_id: UUID,
    payload: PolicyUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_policy(db, current_user, policy_id, payload)


@router.delete("/policies/{policy_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_policy(
    policy_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await delete_policy(db, current_user, policy_id)


@router.get("/purchases/{purchase_id}/return-eligibility")
async def get_return_eligibility(
    purchase_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await check_purchase_return_eligibility(db, current_user, purchase_id)


@router.get("/warranties", response_model=list[WarrantyOut])
async def get_warranties(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_warranties(db, current_user)


@router.post("/warranties", response_model=WarrantyOut, status_code=status.HTTP_201_CREATED)
async def add_warranty(
    payload: WarrantyCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await create_warranty(db, current_user, payload)


@router.get("/returns", response_model=list[ReturnOut])
async def get_returns(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_returns(db, current_user)


@router.post("/returns", response_model=ReturnOut, status_code=status.HTTP_201_CREATED)
async def add_return(
    payload: ReturnCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await create_return_request(db, current_user, payload)


@router.patch("/returns/{return_id}", response_model=ReturnOut)
async def patch_return(
    return_id: UUID,
    payload: ReturnUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_return_status(db, current_user, return_id, payload)
