from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.database import get_db
from app.notifications.models import Notification
from app.policies.models import ReturnRequest, Warranty
from app.purchases.models import PurchaseItem
from app.refunds.models import Refund
from app.users.models import User

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview")
async def analytics_overview(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(UTC)
    soon = now + timedelta(days=30)

    total_purchases = (
        await db.execute(
            select(func.count(PurchaseItem.id)).where(PurchaseItem.user_id == current_user.id)
        )
    ).scalar_one()

    total_value_minor = (
        await db.execute(
            select(func.coalesce(func.sum(PurchaseItem.total_price_minor), 0)).where(
                PurchaseItem.user_id == current_user.id
            )
        )
    ).scalar_one()

    active_warranties = (
        await db.execute(
            select(func.count(Warranty.id)).where(
                Warranty.user_id == current_user.id, Warranty.end_date >= now
            )
        )
    ).scalar_one()

    expiring_warranties = (
        await db.execute(
            select(func.count(Warranty.id)).where(
                Warranty.user_id == current_user.id,
                Warranty.end_date >= now,
                Warranty.end_date <= soon,
            )
        )
    ).scalar_one()

    pending_refunds_minor = (
        await db.execute(
            select(func.coalesce(func.sum(Refund.expected_amount_minor), 0)).where(
                Refund.user_id == current_user.id,
                Refund.status.in_(["EXPECTED", "INITIATED", "PROCESSING", "OVERDUE"]),
            )
        )
    ).scalar_one()

    reconciled_refunds_minor = (
        await db.execute(
            select(func.coalesce(func.sum(Refund.expected_amount_minor), 0)).where(
                Refund.user_id == current_user.id,
                Refund.status.in_(["RECONCILED", "CREDITED"]),
            )
        )
    ).scalar_one()

    open_returns = (
        await db.execute(
            select(func.count(ReturnRequest.id)).where(
                ReturnRequest.user_id == current_user.id,
                ReturnRequest.status.in_(["REQUESTED", "APPROVED", "PICKUP_PENDING"]),
            )
        )
    ).scalar_one()

    unread_notifications = (
        await db.execute(
            select(func.count(Notification.id)).where(
                Notification.user_id == current_user.id, Notification.read_at.is_(None)
            )
        )
    ).scalar_one()

    # Category breakdown
    cat_rows = (
        await db.execute(
            select(
                PurchaseItem.category,
                func.count(PurchaseItem.id),
                func.coalesce(func.sum(PurchaseItem.total_price_minor), 0),
            )
            .where(PurchaseItem.user_id == current_user.id)
            .group_by(PurchaseItem.category)
        )
    ).all()

    return {
        "currency": current_user.preferred_currency,
        "total_purchases": int(total_purchases),
        "total_value_minor": int(total_value_minor),
        "active_warranties": int(active_warranties),
        "expiring_warranties": int(expiring_warranties),
        "pending_refunds_minor": int(pending_refunds_minor),
        "reconciled_refunds_minor": int(reconciled_refunds_minor),
        "open_returns": int(open_returns),
        "unread_notifications": int(unread_notifications),
        "by_category": [
            {"category": row[0], "count": int(row[1]), "total_minor": int(row[2])}
            for row in cat_rows
        ],
    }
