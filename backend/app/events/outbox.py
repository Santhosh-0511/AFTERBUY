import json
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import get_redis
from app.events.models import OutboxEvent


def build_event_envelope(
    event_type: str,
    user_id: uuid.UUID,
    entity_id: uuid.UUID,
    payload: dict,
    correlation_id: uuid.UUID | None = None,
) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "schema_version": 1,
        "user_id": str(user_id),
        "entity_id": str(entity_id),
        "correlation_id": str(correlation_id or uuid.uuid4()),
        "occurred_at": datetime.now(UTC).isoformat(),
        "payload": payload,
    }


def enqueue_outbox_event(
    db: AsyncSession,
    *,
    event_type: str,
    aggregate_type: str,
    aggregate_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: dict,
) -> OutboxEvent:
    envelope = build_event_envelope(
        event_type=event_type,
        user_id=user_id,
        entity_id=aggregate_id,
        payload=payload,
    )
    event = OutboxEvent(
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        payload=envelope,
        publication_status="PENDING",
    )
    db.add(event)
    return event


def _stream_for_event(event_type: str) -> str:
    prefix = event_type.split(".", 1)[0]
    mapping = {
        "document": "document.processing",
        "purchase": "purchase.events",
        "policy": "policy.processing",
        "refund": "refund.reconciliation",
        "notification": "notification.jobs",
        "agent": "agent.execution",
    }
    return mapping.get(prefix, "purchase.events")


async def relay_pending_events(db: AsyncSession, batch_size: int = 50) -> int:
    """Publish pending outbox events to Redis Streams. Returns count published."""
    result = await db.execute(
        select(OutboxEvent)
        .where(OutboxEvent.publication_status == "PENDING")
        .order_by(OutboxEvent.created_at.asc())
        .limit(batch_size)
    )
    events = result.scalars().all()
    if not events:
        return 0

    try:
        redis_client = await get_redis()
        await redis_client.ping()
    except Exception:
        return 0

    published = 0
    for evt in events:
        stream = _stream_for_event(evt.event_type)
        try:
            await redis_client.xadd(
                stream,
                {"event_type": evt.event_type, "data": json.dumps(evt.payload)},
            )
            user_id = evt.payload.get("user_id")
            if user_id:
                await redis_client.publish(f"ws:user:{user_id}", json.dumps(evt.payload))
            evt.publication_status = "PUBLISHED"
            evt.published_at = datetime.now(UTC)
            published += 1
        except Exception:
            evt.retry_count += 1
            if evt.retry_count >= 5:
                evt.publication_status = "FAILED"
                await redis_client.xadd(
                    "failed.jobs",
                    {"event_type": evt.event_type, "data": json.dumps(evt.payload)},
                )
    await db.commit()
    return published
