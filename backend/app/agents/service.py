import time
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.models import AgentRun, SupportCase
from app.agents.schemas import PrepareSupportRequest, SupportCaseUpdateRequest
from app.agents.workflows import redact_pii, support_workflow
from app.core.exceptions import NotFoundError
from app.documents.models import Document, DocumentLink
from app.policies.models import Warranty
from app.policies.service import check_purchase_return_eligibility
from app.purchases.models import PurchaseItem
from app.users.models import User

__all__ = ["redact_pii", "prepare_support_case", "list_support_cases", "update_support_case"]


async def prepare_support_case(
    db: AsyncSession, user: User, payload: PrepareSupportRequest
) -> SupportCase:
    t0 = time.monotonic()

    item = (
        await db.execute(
            select(PurchaseItem)
            .options(selectinload(PurchaseItem.order))
            .where(PurchaseItem.id == payload.purchase_item_id, PurchaseItem.user_id == user.id)
        )
    ).scalar_one_or_none()
    if not item:
        raise NotFoundError("Purchase not found")

    eligibility = await check_purchase_return_eligibility(db, user, item.id)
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
    linked_docs = (
        (
            await db.execute(
                select(Document)
                .join(DocumentLink, DocumentLink.document_id == Document.id)
                .where(
                    DocumentLink.entity_type == "purchase_item",
                    DocumentLink.entity_id == item.id,
                    Document.user_id == user.id,
                )
            )
        )
        .scalars()
        .all()
    )

    merchant_name = item.order.merchant_name if item.order else "Merchant"
    order_ref = (
        item.order.external_order_id if item.order and item.order.external_order_id else "N/A"
    )

    evidence_refs = [
        {
            "type": "purchase",
            "id": str(item.id),
            "label": f"{item.product_name} (Order: {order_ref})",
        }
    ]
    for d in linked_docs:
        evidence_refs.append(
            {
                "type": "document",
                "id": str(d.id),
                "label": f"{d.document_type.title()}: {d.original_filename}",
            }
        )
    for w in warranties:
        evidence_refs.append(
            {
                "type": "warranty",
                "id": str(w.id),
                "label": f"{w.provider} ({w.warranty_type}, expires {w.end_date.date().isoformat()})",
            }
        )

    now = datetime.now(UTC)
    active_warranty = next(
        (
            w
            for w in warranties
            if (w.end_date.replace(tzinfo=UTC) if w.end_date.tzinfo is None else w.end_date) >= now
        ),
        None,
    )
    allow_llm = (
        user.preferences.privacy_preferences.get("allow_llm_document_processing", False)
        if user.preferences
        else False
    )

    result_state = await support_workflow.ainvoke(
        {
            "product_name": item.product_name,
            "merchant_name": merchant_name,
            "order_ref": order_ref,
            "serial_number": item.serial_number,
            "issue_description": payload.issue_description,
            "user_display_name": user.display_name,
            "eligibility": eligibility,
            "active_warranty_provider": active_warranty.provider if active_warranty else None,
            "active_warranty_end_date": (
                active_warranty.end_date.date().isoformat() if active_warranty else None
            ),
            "linked_invoice_filename": linked_docs[0].original_filename if linked_docs else None,
            "allow_llm": allow_llm,
            "checklist": [],
            "draft_message": "",
            "used_llm": False,
            "token_usage": {},
        }
    )

    case = SupportCase(
        user_id=user.id,
        purchase_item_id=item.id,
        issue_description=payload.issue_description.strip(),
        draft_message=result_state["draft_message"],
        checklist=result_state["checklist"],
        evidence_refs=evidence_refs,
        status="DRAFT_READY",
    )
    db.add(case)

    elapsed_ms = int((time.monotonic() - t0) * 1000)
    db.add(
        AgentRun(
            user_id=user.id,
            agent_type="customer_support_langgraph",
            workflow_version="2.0",
            status="COMPLETED",
            used_llm=result_state["used_llm"],
            token_usage=result_state["token_usage"],
            execution_time_ms=elapsed_ms,
            output_summary={"eligibility": eligibility["eligibility_status"]},
        )
    )
    await db.commit()
    await db.refresh(case)
    return case


async def list_support_cases(db: AsyncSession, user: User) -> list[SupportCase]:
    result = await db.execute(
        select(SupportCase)
        .where(SupportCase.user_id == user.id)
        .order_by(SupportCase.created_at.desc())
    )
    return list(result.scalars().all())


async def update_support_case(
    db: AsyncSession, user: User, case_id: UUID, payload: SupportCaseUpdateRequest
) -> SupportCase:
    case = (
        await db.execute(
            select(SupportCase).where(SupportCase.id == case_id, SupportCase.user_id == user.id)
        )
    ).scalar_one_or_none()
    if not case:
        raise NotFoundError("Support case not found")

    if payload.draft_message is not None:
        case.draft_message = payload.draft_message
    if payload.status is not None:
        case.status = payload.status
    if payload.resolution is not None:
        case.resolution = payload.resolution

    await db.commit()
    await db.refresh(case)
    return case
