from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.notifications.service import schedule_notification
from app.policies.engine import evaluate_return_eligibility
from app.policies.models import Policy, PolicyRule, ReturnRequest, Warranty
from app.policies.schemas import (
    PolicyCreateRequest,
    PolicyUpdateRequest,
    ReturnCreateRequest,
    ReturnUpdateRequest,
    WarrantyCreateRequest,
)
from app.purchases.models import PurchaseItem
from app.users.models import User


async def create_policy(db: AsyncSession, user: User, payload: PolicyCreateRequest) -> Policy:
    policy = Policy(
        user_id=user.id,
        merchant_name=payload.merchant_name.strip(),
        policy_type=payload.policy_type,
        product_category=payload.product_category.strip().lower(),
        source_url=payload.source_url,
        raw_text=payload.raw_text,
        verification_status="verified",
    )
    db.add(policy)
    await db.flush()

    rule = PolicyRule(
        policy_id=policy.id,
        rule_type=payload.rule.rule_type,
        structured_rule={
            "window_days": payload.rule.window_days,
            "deadline_from": payload.rule.deadline_from,
            "replacement_allowed": payload.rule.replacement_allowed,
            "refund_allowed": payload.rule.refund_allowed,
            "exceptions": payload.rule.exceptions,
        },
        source_reference=payload.rule.source_reference or payload.source_url,
        validation_status="verified",
    )
    db.add(rule)
    await db.commit()

    result = await db.execute(
        select(Policy).options(selectinload(Policy.rules)).where(Policy.id == policy.id)
    )
    return result.scalar_one()


async def list_policies(db: AsyncSession, user: User) -> list[Policy]:
    result = await db.execute(
        select(Policy)
        .options(selectinload(Policy.rules))
        .where(Policy.user_id == user.id)
        .order_by(Policy.created_at.desc())
    )
    return list(result.scalars().all())


async def update_policy(
    db: AsyncSession, user: User, policy_id: UUID, payload: PolicyUpdateRequest
) -> Policy:
    result = await db.execute(
        select(Policy)
        .options(selectinload(Policy.rules))
        .where(Policy.id == policy_id, Policy.user_id == user.id)
    )
    policy = result.scalar_one_or_none()
    if not policy:
        raise NotFoundError("Policy not found")

    if payload.merchant_name is not None:
        policy.merchant_name = payload.merchant_name.strip()
    if payload.product_category is not None:
        policy.product_category = payload.product_category.strip().lower()
    if payload.window_days is not None and policy.rules:
        rule = policy.rules[0]
        rule.structured_rule = {**rule.structured_rule, "window_days": payload.window_days}

    await db.commit()
    refreshed = await db.execute(
        select(Policy).options(selectinload(Policy.rules)).where(Policy.id == policy.id)
    )
    return refreshed.scalar_one()


async def delete_policy(db: AsyncSession, user: User, policy_id: UUID) -> None:
    policy = (
        await db.execute(
            select(Policy).where(Policy.id == policy_id, Policy.user_id == user.id)
        )
    ).scalar_one_or_none()
    if not policy:
        raise NotFoundError("Policy not found")
    await db.delete(policy)
    await db.commit()


async def check_purchase_return_eligibility(
    db: AsyncSession, user: User, purchase_id: UUID
) -> dict:
    item_res = await db.execute(
        select(PurchaseItem)
        .options(selectinload(PurchaseItem.order))
        .where(PurchaseItem.id == purchase_id, PurchaseItem.user_id == user.id)
    )
    item = item_res.scalar_one_or_none()
    if not item:
        raise NotFoundError("Purchase not found")

    merchant_name = item.order.merchant_name if item.order else ""
    policies = (
        (
            await db.execute(
                select(Policy)
                .options(selectinload(Policy.rules))
                .where(
                    Policy.user_id == user.id,
                    Policy.verification_status == "verified",
                    func.lower(func.trim(Policy.merchant_name)) == merchant_name.strip().lower(),
                )
            )
        )
        .scalars()
        .all()
    )

    matched_rule = None
    matched_policy = None
    for p in policies:
        if p.product_category in (item.category.lower(), "general") and p.rules:
            matched_policy = p
            matched_rule = p.rules[0].structured_rule
            if p.product_category == item.category.lower():
                break

    evaluation = evaluate_return_eligibility(
        delivery_date=item.delivery_date,
        order_date=item.order.order_date if item.order else None,
        verified_rule=matched_rule,
    )
    evaluation["purchase_item_id"] = str(item.id)
    evaluation["policy_id"] = str(matched_policy.id) if matched_policy else None
    return evaluation


async def create_warranty(db: AsyncSession, user: User, payload: WarrantyCreateRequest) -> Warranty:
    item = (
        await db.execute(
            select(PurchaseItem).where(
                PurchaseItem.id == payload.purchase_item_id, PurchaseItem.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if not item:
        raise NotFoundError("Purchase not found")

    warranty = Warranty(
        user_id=user.id,
        purchase_item_id=item.id,
        provider=payload.provider.strip(),
        warranty_type=payload.warranty_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        coverage=payload.coverage,
        exclusions=payload.exclusions,
        source_reference=payload.source_reference,
        verification_status="verified",
    )
    db.add(warranty)
    await db.flush()

    # Schedule a 30-day prior expiration reminder
    remind_at = payload.end_date - timedelta(days=30)
    if remind_at > datetime.now(UTC):
        await schedule_notification(
            db,
            user_id=user.id,
            notification_type="warranty.expiring",
            entity_type="warranty",
            entity_id=warranty.id,
            title=f"Warranty expiring soon: {item.product_name}",
            body=f"Your {warranty.provider} warranty expires on {payload.end_date.date().isoformat()}.",
            scheduled_at=remind_at,
            idempotency_key=f"warranty-expiring-{warranty.id}-30d",
        )

    await db.commit()
    await db.refresh(warranty)
    return warranty


async def list_warranties(db: AsyncSession, user: User) -> list[Warranty]:
    result = await db.execute(
        select(Warranty).where(Warranty.user_id == user.id).order_by(Warranty.end_date.asc())
    )
    return list(result.scalars().all())


async def create_return_request(
    db: AsyncSession, user: User, payload: ReturnCreateRequest
) -> ReturnRequest:
    eligibility = await check_purchase_return_eligibility(db, user, payload.purchase_item_id)
    deadline_str = eligibility.get("deadline")
    deadline_dt = datetime.fromisoformat(deadline_str) if deadline_str else None

    ret = ReturnRequest(
        user_id=user.id,
        purchase_item_id=payload.purchase_item_id,
        requested_quantity=payload.requested_quantity,
        reason=payload.reason.strip(),
        status="REQUESTED",
        deadline=deadline_dt,
    )
    db.add(ret)
    await db.commit()
    await db.refresh(ret)
    return ret


async def list_returns(db: AsyncSession, user: User) -> list[ReturnRequest]:
    result = await db.execute(
        select(ReturnRequest)
        .where(ReturnRequest.user_id == user.id)
        .order_by(ReturnRequest.created_at.desc())
    )
    return list(result.scalars().all())


async def update_return_status(
    db: AsyncSession, user: User, return_id: UUID, payload: ReturnUpdateRequest
) -> ReturnRequest:
    ret = (
        await db.execute(
            select(ReturnRequest).where(
                ReturnRequest.id == return_id, ReturnRequest.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if not ret:
        raise NotFoundError("Return request not found")
    ret.status = payload.status
    await db.commit()
    await db.refresh(ret)
    return ret
