from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.redis import get_redis
from app.notifications.models import Notification
from app.users.models import User


async def schedule_notification(
    db: AsyncSession,
    *,
    user_id: UUID,
    notification_type: str,
    entity_type: str,
    entity_id: UUID,
    title: str,
    body: str,
    scheduled_at: datetime,
    idempotency_key: str,
) -> Notification:
    """Create a durable notification record (idempotent) and schedule in Redis Sorted Set."""
    existing = (
        await db.execute(
            select(Notification).where(Notification.idempotency_key == idempotency_key)
        )
    ).scalar_one_or_none()
    if existing:
        return existing

    now = datetime.now(UTC)
    is_immediate = scheduled_at <= now
    notif = Notification(
        user_id=user_id,
        notification_type=notification_type,
        entity_type=entity_type,
        entity_id=entity_id,
        title=title,
        body=body,
        scheduled_at=scheduled_at,
        delivery_status="DELIVERED" if is_immediate else "SCHEDULED",
        delivered_at=now if is_immediate else None,
        idempotency_key=idempotency_key,
    )
    db.add(notif)
    await db.flush()

    if not is_immediate:
        try:
            redis_client = await get_redis()
            await redis_client.zadd(
                "reminders:scheduled", {str(notif.id): scheduled_at.timestamp()}
            )
        except Exception:
            pass

    return notif


async def list_notifications(db: AsyncSession, user: User) -> list[Notification]:
    result = await db.execute(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.scheduled_at.desc())
        .limit(100)
    )
    return list(result.scalars().all())


async def mark_notification_read(
    db: AsyncSession, user: User, notification_id: UUID
) -> Notification:
    result = await db.execute(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user.id
        )
    )
    notif = result.scalar_one_or_none()
    if not notif:
        raise NotFoundError("Notification not found")
    notif.read_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(notif)
    return notif


async def mark_all_notifications_read(db: AsyncSession, user: User) -> int:
    now = datetime.now(UTC)
    result = await db.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        .values(read_at=now)
    )
    await db.commit()
    return int(result.rowcount or 0)


async def delete_notification(db: AsyncSession, user: User, notification_id: UUID) -> None:
    result = await db.execute(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user.id
        )
    )
    notif = result.scalar_one_or_none()
    if not notif:
        raise NotFoundError("Notification not found")
    await db.delete(notif)
    await db.commit()
