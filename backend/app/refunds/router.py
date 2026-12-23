from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.database import get_db
from app.refunds.schemas import (
    ConfirmMatchRequest,
    RefundCreateRequest,
    RefundMatchOut,
    RefundOut,
    TransactionOut,
)
from app.refunds.service import (
    confirm_refund_match,
    create_refund,
    import_transactions_csv,
    list_refund_matches,
    list_refunds,
    list_transactions,
    run_reconciliation,
)
from app.users.models import User

router = APIRouter(tags=["refunds-transactions"])


@router.get("/refunds", response_model=list[RefundOut])
async def get_refunds(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_refunds(db, current_user)


@router.post("/refunds", response_model=RefundOut, status_code=status.HTTP_201_CREATED)
async def add_refund(
    payload: RefundCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await create_refund(db, current_user, payload)


@router.post("/refunds/reconcile", response_model=list[RefundMatchOut])
async def reconcile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await run_reconciliation(db, current_user)


@router.get("/refunds/{refund_id}/matches", response_model=list[RefundMatchOut])
async def get_matches(
    refund_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_refund_matches(db, current_user, refund_id)


@router.post("/refunds/{refund_id}/confirm-match", response_model=RefundMatchOut)
async def confirm_match(
    refund_id: UUID,
    payload: ConfirmMatchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await confirm_refund_match(db, current_user, refund_id, payload)


@router.post("/transactions/import")
async def import_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await import_transactions_csv(db, current_user, file)


@router.get("/transactions", response_model=list[TransactionOut])
async def get_transactions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_transactions(db, current_user)
