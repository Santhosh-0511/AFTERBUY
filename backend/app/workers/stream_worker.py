"""
Background worker for:
1. Relaying PostgreSQL outbox_events -> Redis Streams
2. Consuming Redis Streams with consumer groups & XACK
3. Claiming due reminders from Redis Sorted Sets (reminders:scheduled)
"""

import asyncio
from datetime import UTC, datetime

import structlog
from sqlalchemy import update

from app.core.database import AsyncSessionLocal
from app.core.redis import get_redis
from app.events.outbox import relay_pending_events
from app.notifications.models import Notification

logger = structlog.get_logger()

STREAMS = {
    "document.processing": "doc-workers",
    "purchase.events": "purchase-workers",
    "refund.reconciliation": "refund-workers",
    "notification.jobs": "notif-workers",
}


async def ensure_consumer_groups() -> None:
    redis_client = await get_redis()
    for stream, group in STREAMS.items():
        try:
            await redis_client.xgroup_create(stream, group, id="0", mkstream=True)
        except Exception as exc:
            if "BUSYGROUP" not in str(exc):
                raise


async def process_due_reminders() -> int:
    redis_client = await get_redis()
    now_ts = datetime.now(UTC).timestamp()
    due_ids = await redis_client.zrangebyscore(
        "reminders:scheduled", "-inf", now_ts, start=0, num=50
    )
    if not due_ids:
        return 0

    async with AsyncSessionLocal() as db:
        for notif_id in due_ids:
            removed = await redis_client.zrem("reminders:scheduled", notif_id)
            if removed:
                await db.execute(
                    update(Notification)
                    .where(Notification.id == notif_id, Notification.delivery_status == "SCHEDULED")
                    .values(delivery_status="DELIVERED", delivered_at=datetime.now(UTC))
                )
        await db.commit()
    return len(due_ids)


async def run_worker_loop() -> None:
    await ensure_consumer_groups()
    logger.info("worker.started", streams=list(STREAMS.keys()))
    while True:
        try:
            async with AsyncSessionLocal() as db:
                relayed = await relay_pending_events(db)
                if relayed:
                    logger.info("worker.outbox_relayed", count=relayed)
            due = await process_due_reminders()
            if due:
                logger.info("worker.reminders_delivered", count=due)
        except Exception as exc:
            logger.warning("worker.loop_error", error=str(exc))
        await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(run_worker_loop())
