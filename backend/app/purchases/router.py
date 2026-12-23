from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.database import get_db
from app.documents.schemas import DocumentOut
from app.purchases.schemas import (
    PurchaseCreateRequest,
    PurchaseItemOut,
    PurchaseUpdateRequest,
)
from app.purchases.service import (
    create_manual_purchase,
    delete_purchase,
    get_purchase,
    get_purchase_documents,
    get_purchase_timeline,
    list_purchases,
    update_purchase,
)
from app.users.models import User

router = APIRouter(prefix="/purchases", tags=["purchases"])


@router.get("", response_model=list[PurchaseItemOut])
async def get_purchases(
    q: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    sort_by: str = Query(default="created_at"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_purchases(
        db,
        current_user,
        q=q,
        category=category,
        status=status_filter,
        sort_by=sort_by,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=PurchaseItemOut, status_code=status.HTTP_201_CREATED)
async def create_purchase(
    payload: PurchaseCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await create_manual_purchase(db, current_user, payload)


@router.get("/{purchase_id}", response_model=PurchaseItemOut)
async def get_purchase_detail(
    purchase_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_purchase(db, current_user, purchase_id)


@router.patch("/{purchase_id}", response_model=PurchaseItemOut)
async def patch_purchase(
    purchase_id: UUID,
    payload: PurchaseUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_purchase(db, current_user, purchase_id, payload)


@router.delete("/{purchase_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_purchase(
    purchase_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await delete_purchase(db, current_user, purchase_id)


@router.get("/{purchase_id}/timeline")
async def purchase_timeline(
    purchase_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_purchase_timeline(db, current_user, purchase_id)


@router.get("/{purchase_id}/documents", response_model=list[DocumentOut])
async def purchase_documents(
    purchase_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_purchase_documents(db, current_user, purchase_id)
