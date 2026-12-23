from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.purchases.models import PurchaseItem
from app.recalls.models import RecallAlert
from app.recalls.schemas import RecallAlertOut, RecallNoticeInput, RecallStatusUpdate
from app.users.models import User

router = APIRouter(prefix="/recalls", tags=["recalls"])


@router.get("", response_model=list[RecallAlertOut])
async def list_recalls(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(RecallAlert)
        .where(RecallAlert.user_id == current_user.id)
        .order_by(RecallAlert.created_at.desc())
    )
    return list(result.scalars().all())


@router.post("/check", response_model=list[RecallAlertOut], status_code=status.HTTP_201_CREATED)
async def check_recall_against_purchases(
    payload: RecallNoticeInput,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Match an official recall notice against owned purchases using exact brand/model identifiers.
    Never classifies as 'confirmed' without exact brand + model_number match.
    """
    items = (
        (await db.execute(select(PurchaseItem).where(PurchaseItem.user_id == current_user.id)))
        .scalars()
        .all()
    )

    target_brand = payload.brand.strip().lower()
    target_model = (payload.model_number or "").strip().lower()

    created: list[RecallAlert] = []
    for item in items:
        item_brand = (item.brand or "").strip().lower()
        item_model = (item.model_number or "").strip().lower()
        if not item_brand or item_brand != target_brand:
            continue

        if target_model and item_model and item_model == target_model:
            confidence = "confirmed"
        elif not target_model or not item_model:
            confidence = "possible"
        else:
            continue

        alert = RecallAlert(
            user_id=current_user.id,
            purchase_item_id=item.id,
            brand=payload.brand.strip(),
            model_number=payload.model_number,
            recall_title=payload.recall_title.strip(),
            official_url=payload.official_url,
            match_confidence=confidence,
            status="OPEN",
            notes=payload.notes,
        )
        db.add(alert)
        created.append(alert)

    await db.commit()
    for a in created:
        await db.refresh(a)
    return created


@router.patch("/{recall_id}", response_model=RecallAlertOut)
async def update_recall(
    recall_id: UUID,
    payload: RecallStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    alert = (
        await db.execute(
            select(RecallAlert).where(
                RecallAlert.id == recall_id, RecallAlert.user_id == current_user.id
            )
        )
    ).scalar_one_or_none()
    if not alert:
        raise NotFoundError("Recall alert not found")
    alert.status = payload.status
    await db.commit()
    await db.refresh(alert)
    return alert
