from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.maintenance.calculator import compare_repair_vs_replacement
from app.maintenance.models import MaintenanceRecord, MaintenanceSchedule
from app.maintenance.schemas import (
    MaintenanceRecordCreate,
    MaintenanceRecordOut,
    MaintenanceScheduleCreate,
    MaintenanceScheduleOut,
    RepairVsReplaceRequest,
)
from app.notifications.service import schedule_notification
from app.purchases.models import PurchaseItem
from app.users.models import User

router = APIRouter(prefix="/maintenance", tags=["maintenance"])


@router.get("/schedules", response_model=list[MaintenanceScheduleOut])
async def list_schedules(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(MaintenanceSchedule)
        .where(MaintenanceSchedule.user_id == current_user.id)
        .order_by(MaintenanceSchedule.next_due_date.asc())
    )
    return list(result.scalars().all())


@router.post(
    "/schedules", response_model=MaintenanceScheduleOut, status_code=status.HTTP_201_CREATED
)
async def create_schedule(
    payload: MaintenanceScheduleCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    item = (
        await db.execute(
            select(PurchaseItem).where(
                PurchaseItem.id == payload.purchase_item_id,
                PurchaseItem.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if not item:
        raise NotFoundError("Purchase not found")

    sched = MaintenanceSchedule(
        user_id=current_user.id,
        purchase_item_id=item.id,
        maintenance_type=payload.maintenance_type.strip(),
        interval_days=payload.interval_days,
        next_due_date=payload.next_due_date,
        source_reference=payload.source_reference,
    )
    db.add(sched)
    await db.flush()

    remind_at = payload.next_due_date - timedelta(days=3)
    if remind_at > datetime.now(UTC):
        await schedule_notification(
            db,
            user_id=current_user.id,
            notification_type="maintenance.due",
            entity_type="maintenance_schedule",
            entity_id=sched.id,
            title=f"Maintenance due: {item.product_name}",
            body=f"{sched.maintenance_type} is scheduled for {payload.next_due_date.date().isoformat()}.",
            scheduled_at=remind_at,
            idempotency_key=f"maint-due-{sched.id}-{payload.next_due_date.date().isoformat()}",
        )

    await db.commit()
    await db.refresh(sched)
    return sched


@router.get("/records", response_model=list[MaintenanceRecordOut])
async def list_records(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(MaintenanceRecord)
        .where(MaintenanceRecord.user_id == current_user.id)
        .order_by(MaintenanceRecord.service_date.desc())
    )
    return list(result.scalars().all())


@router.post("/records", response_model=MaintenanceRecordOut, status_code=status.HTTP_201_CREATED)
async def create_record(
    payload: MaintenanceRecordCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    item = (
        await db.execute(
            select(PurchaseItem).where(
                PurchaseItem.id == payload.purchase_item_id,
                PurchaseItem.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if not item:
        raise NotFoundError("Purchase not found")

    rec = MaintenanceRecord(
        user_id=current_user.id,
        purchase_item_id=item.id,
        service_date=payload.service_date,
        service_type=payload.service_type.strip(),
        service_provider=payload.service_provider,
        cost_minor=payload.cost_minor,
        currency=payload.currency.upper(),
        notes=payload.notes,
    )
    db.add(rec)
    await db.commit()
    await db.refresh(rec)
    return rec


@router.post("/repair-vs-replace")
async def repair_vs_replace(
    payload: RepairVsReplaceRequest,
    _current_user: User = Depends(get_current_user),
):
    return compare_repair_vs_replacement(
        repair_cost_minor=payload.repair_cost_minor,
        expected_life_after_repair_years=payload.expected_life_after_repair_years,
        replacement_cost_minor=payload.replacement_cost_minor,
        expected_new_product_life_years=payload.expected_new_product_life_years,
        annual_operating_diff_minor=payload.annual_operating_diff_minor,
        resale_value_minor=payload.resale_value_minor,
    )
