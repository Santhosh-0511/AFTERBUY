from uuid import UUID

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.documents.models import Document, DocumentLink
from app.events.outbox import enqueue_outbox_event
from app.maintenance.models import MaintenanceSchedule
from app.notifications.models import Notification
from app.policies.models import ReturnRequest, Warranty
from app.purchases.models import Order, PurchaseItem
from app.purchases.schemas import PurchaseCreateRequest, PurchaseUpdateRequest
from app.users.models import AuditLog, User


async def list_purchases(
    db: AsyncSession,
    user: User,
    *,
    q: str | None = None,
    category: str | None = None,
    status: str | None = None,
    sort_by: str = "created_at",
    limit: int = 50,
    offset: int = 0,
) -> list[PurchaseItem]:
    stmt = (
        select(PurchaseItem)
        .options(selectinload(PurchaseItem.order))
        .where(PurchaseItem.user_id == user.id)
    )
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                PurchaseItem.product_name.ilike(pattern),
                PurchaseItem.brand.ilike(pattern),
                PurchaseItem.model_number.ilike(pattern),
            )
        )
    if category:
        stmt = stmt.where(PurchaseItem.category == category)
    if status:
        stmt = stmt.where(PurchaseItem.ownership_status == status)

    if sort_by == "price_desc":
        stmt = stmt.order_by(PurchaseItem.total_price_minor.desc())
    elif sort_by == "price_asc":
        stmt = stmt.order_by(PurchaseItem.total_price_minor.asc())
    else:
        stmt = stmt.order_by(PurchaseItem.created_at.desc())

    stmt = stmt.limit(limit).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def create_manual_purchase(
    db: AsyncSession,
    user: User,
    payload: PurchaseCreateRequest,
) -> PurchaseItem:
    order = Order(
        user_id=user.id,
        merchant_name=payload.merchant_name.strip(),
        external_order_id=payload.external_order_id,
        invoice_number=payload.invoice_number,
        order_date=payload.order_date,
        total_amount_minor=payload.total_price_minor,
        currency=payload.currency.upper(),
        status="DELIVERED" if payload.delivery_date else "ORDERED",
    )
    db.add(order)
    await db.flush()

    unit_price = payload.total_price_minor // max(1, payload.quantity)
    item = PurchaseItem(
        user_id=user.id,
        order_id=order.id,
        product_name=payload.product_name.strip(),
        brand=payload.brand,
        model_number=payload.model_number,
        category=payload.category,
        quantity=payload.quantity,
        unit_price_minor=unit_price,
        total_price_minor=payload.total_price_minor,
        currency=payload.currency.upper(),
        serial_number=payload.serial_number,
        delivery_date=payload.delivery_date,
        ownership_status="ACTIVE",
        notes=payload.notes,
    )
    db.add(item)
    await db.flush()

    enqueue_outbox_event(
        db,
        event_type="purchase.created",
        aggregate_type="purchase_item",
        aggregate_id=item.id,
        user_id=user.id,
        payload={"purchase_id": str(item.id)},
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="purchase.created",
            entity_type="purchase_item",
            entity_id=str(item.id),
        )
    )
    await db.commit()
    return await get_purchase(db, user, item.id)


async def get_purchase(db: AsyncSession, user: User, purchase_id: UUID) -> PurchaseItem:
    result = await db.execute(
        select(PurchaseItem)
        .options(selectinload(PurchaseItem.order))
        .where(PurchaseItem.id == purchase_id, PurchaseItem.user_id == user.id)
    )
    item = result.scalar_one_or_none()
    if not item:
        raise NotFoundError("Purchase not found")
    return item


async def update_purchase(
    db: AsyncSession,
    user: User,
    purchase_id: UUID,
    payload: PurchaseUpdateRequest,
) -> PurchaseItem:
    item = await get_purchase(db, user, purchase_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(item, field, value)

    db.add(
        AuditLog(
            user_id=user.id,
            action="purchase.updated",
            entity_type="purchase_item",
            entity_id=str(item.id),
            details={"fields": list(updates.keys())},
        )
    )
    await db.commit()
    return await get_purchase(db, user, item.id)


async def delete_purchase(db: AsyncSession, user: User, purchase_id: UUID) -> None:
    item = await get_purchase(db, user, purchase_id)
    warranty_ids = list(
        (
            await db.execute(
                select(Warranty.id).where(
                    Warranty.purchase_item_id == item.id, Warranty.user_id == user.id
                )
            )
        )
        .scalars()
        .all()
    )
    schedule_ids = list(
        (
            await db.execute(
                select(MaintenanceSchedule.id).where(
                    MaintenanceSchedule.purchase_item_id == item.id,
                    MaintenanceSchedule.user_id == user.id,
                )
            )
        )
        .scalars()
        .all()
    )

    notif_conditions = [
        (Notification.entity_type == "purchase_item") & (Notification.entity_id == item.id)
    ]
    if warranty_ids:
        notif_conditions.append(
            (Notification.entity_type == "warranty") & (Notification.entity_id.in_(warranty_ids))
        )
    if schedule_ids:
        notif_conditions.append(
            (Notification.entity_type == "maintenance_schedule")
            & (Notification.entity_id.in_(schedule_ids))
        )

    await db.execute(
        delete(Notification).where(Notification.user_id == user.id, or_(*notif_conditions))
    )
    await db.delete(item)
    await db.commit()


async def get_purchase_timeline(db: AsyncSession, user: User, purchase_id: UUID) -> list[dict]:
    item = await get_purchase(db, user, purchase_id)
    events: list[dict] = [
        {
            "event": "Purchase recorded",
            "timestamp": item.created_at.isoformat(),
            "detail": f"{item.product_name} ({item.currency} {item.total_price_minor / 100:.2f})",
        }
    ]
    if item.delivery_date:
        events.append(
            {
                "event": "Product delivered",
                "timestamp": item.delivery_date.isoformat(),
                "detail": f"Delivered from {item.order.merchant_name if item.order else 'merchant'}",
            }
        )

    warranties = (
        (
            await db.execute(
                select(Warranty).where(
                    Warranty.purchase_item_id == item.id, Warranty.user_id == user.id
                )
            )
        )
        .scalars()
        .all()
    )
    for w in warranties:
        events.append(
            {
                "event": f"Warranty ({w.warranty_type})",
                "timestamp": w.start_date.isoformat(),
                "detail": f"{w.provider} until {w.end_date.date().isoformat()}",
            }
        )

    returns = (
        (
            await db.execute(
                select(ReturnRequest).where(
                    ReturnRequest.purchase_item_id == item.id, ReturnRequest.user_id == user.id
                )
            )
        )
        .scalars()
        .all()
    )
    for r in returns:
        events.append(
            {
                "event": f"Return {r.status}",
                "timestamp": r.request_date.isoformat(),
                "detail": r.reason,
            }
        )

    events.sort(key=lambda e: e["timestamp"], reverse=True)
    return events


async def get_purchase_documents(
    db: AsyncSession, user: User, purchase_id: UUID
) -> list[Document]:
    await get_purchase(db, user, purchase_id)
    result = await db.execute(
        select(Document)
        .join(DocumentLink, DocumentLink.document_id == Document.id)
        .where(
            DocumentLink.entity_type == "purchase_item",
            DocumentLink.entity_id == purchase_id,
            Document.user_id == user.id,
        )
        .order_by(Document.created_at.desc())
    )
    return list(result.scalars().all())
