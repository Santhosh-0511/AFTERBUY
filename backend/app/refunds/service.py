import csv
import hashlib
import io
from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.events.outbox import enqueue_outbox_event
from app.refunds.models import Refund, RefundMatch, Transaction
from app.refunds.reconciler import match_refunds_bipartite
from app.refunds.schemas import ConfirmMatchRequest, RefundCreateRequest
from app.users.models import User


async def create_refund(db: AsyncSession, user: User, payload: RefundCreateRequest) -> Refund:
    refund = Refund(
        user_id=user.id,
        merchant_name=payload.merchant_name.strip(),
        expected_amount_minor=payload.expected_amount_minor,
        currency=payload.currency.upper(),
        initiation_date=payload.initiation_date or datetime.now(UTC),
        expected_settlement_date=payload.expected_settlement_date,
        external_reference=payload.external_reference,
        payment_method=payload.payment_method,
        order_id=payload.order_id,
        return_id=payload.return_id,
        status="INITIATED",
    )
    db.add(refund)
    await db.flush()
    enqueue_outbox_event(
        db,
        event_type="refund.initiated",
        aggregate_type="refund",
        aggregate_id=refund.id,
        user_id=user.id,
        payload={"refund_id": str(refund.id)},
    )
    await db.commit()
    await db.refresh(refund)
    return refund


async def list_refunds(db: AsyncSession, user: User) -> list[Refund]:
    result = await db.execute(
        select(Refund).where(Refund.user_id == user.id).order_by(Refund.created_at.desc())
    )
    return list(result.scalars().all())


async def import_transactions_csv(db: AsyncSession, user: User, file: UploadFile) -> dict:
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty CSV file")

    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid CSV headers")

    imported = 0
    skipped_duplicates = 0
    for row in reader:
        norm = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        raw_amount = norm.get("amount") or norm.get("credit") or norm.get("amount_minor")
        raw_date = norm.get("date") or norm.get("transaction_date")
        desc = (
            norm.get("description")
            or norm.get("merchant")
            or norm.get("merchant_description")
            or ""
        )
        ref = norm.get("reference") or norm.get("ref") or None
        currency = (norm.get("currency") or user.preferred_currency or "USD").upper()[:3]

        if not raw_amount or not raw_date:
            continue

        try:
            if "amount_minor" in norm and norm["amount_minor"]:
                amount_minor = abs(int(norm["amount_minor"]))
            else:
                amount_minor = abs(int(round(float(raw_amount.replace(",", "")) * 100)))
        except ValueError:
            continue

        parsed_dt = None
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
            try:
                parsed_dt = datetime.strptime(raw_date[:10], fmt).replace(tzinfo=UTC)
                break
            except ValueError:
                continue
        if not parsed_dt:
            continue

        fp_src = (
            f"{user.id}|{parsed_dt.date().isoformat()}|{amount_minor}|{currency}|{desc}|{ref or ''}"
        )
        fp = hashlib.sha256(fp_src.encode("utf-8")).hexdigest()

        existing = (
            await db.execute(select(Transaction).where(Transaction.transaction_fingerprint == fp))
        ).scalar_one_or_none()
        if existing:
            skipped_duplicates += 1
            continue

        tx = Transaction(
            user_id=user.id,
            amount_minor=amount_minor,
            currency=currency,
            transaction_date=parsed_dt,
            direction="CREDIT",
            merchant_description=desc or "Bank credit",
            reference=ref,
            transaction_fingerprint=fp,
        )
        db.add(tx)
        imported += 1

    await db.commit()
    return {"imported": imported, "skipped_duplicates": skipped_duplicates}


async def list_transactions(db: AsyncSession, user: User) -> list[Transaction]:
    result = await db.execute(
        select(Transaction)
        .where(Transaction.user_id == user.id)
        .order_by(Transaction.transaction_date.desc())
    )
    return list(result.scalars().all())


async def run_reconciliation(db: AsyncSession, user: User) -> list[RefundMatch]:
    open_refunds = (
        (
            await db.execute(
                select(Refund).where(
                    Refund.user_id == user.id,
                    Refund.status.in_(["EXPECTED", "INITIATED", "PROCESSING", "OVERDUE"]),
                )
            )
        )
        .scalars()
        .all()
    )

    already_matched_tx_ids = set(
        (
            await db.execute(
                select(RefundMatch.transaction_id)
                .join(Refund, RefundMatch.refund_id == Refund.id)
                .where(
                    Refund.user_id == user.id,
                    RefundMatch.verification_status.in_(["CONFIRMED", "PENDING_CONFIRMATION"]),
                )
            )
        )
        .scalars()
        .all()
    )

    candidate_txs = (
        (
            await db.execute(
                select(Transaction).where(
                    Transaction.user_id == user.id, Transaction.direction == "CREDIT"
                )
            )
        )
        .scalars()
        .all()
    )
    available_txs = [t for t in candidate_txs if t.id not in already_matched_tx_ids]

    refund_dicts = [
        {
            "id": r.id,
            "merchant_name": r.merchant_name,
            "expected_amount_minor": r.expected_amount_minor,
            "currency": r.currency,
            "initiation_date": r.initiation_date,
            "external_reference": r.external_reference,
        }
        for r in open_refunds
    ]
    tx_dicts = [
        {
            "id": t.id,
            "amount_minor": t.amount_minor,
            "currency": t.currency,
            "transaction_date": t.transaction_date,
            "merchant_description": t.merchant_description,
            "reference": t.reference,
        }
        for t in available_txs
    ]

    proposals = match_refunds_bipartite(refund_dicts, tx_dicts)
    created_matches: list[RefundMatch] = []
    refund_by_id = {r.id: r for r in open_refunds}

    for prop in proposals:
        match = RefundMatch(
            refund_id=prop["refund_id"],
            transaction_id=prop["transaction_id"],
            matched_amount_minor=prop["matched_amount_minor"],
            confidence_score=prop["confidence_score"],
            matching_method=prop["matching_method"],
            verification_status=prop["verification_status"],
        )
        db.add(match)
        created_matches.append(match)

        ref_obj = refund_by_id.get(prop["refund_id"])
        if ref_obj and prop["verification_status"] == "CONFIRMED":
            if prop["matched_amount_minor"] >= ref_obj.expected_amount_minor:
                ref_obj.status = "RECONCILED"
            else:
                ref_obj.status = "PARTIALLY_CREDITED"
            enqueue_outbox_event(
                db,
                event_type="refund.reconciled",
                aggregate_type="refund",
                aggregate_id=ref_obj.id,
                user_id=user.id,
                payload={"refund_id": str(ref_obj.id)},
            )

    await db.commit()
    for m in created_matches:
        await db.refresh(m)
    return created_matches


async def list_refund_matches(db: AsyncSession, user: User, refund_id: UUID) -> list[RefundMatch]:
    refund = (
        await db.execute(select(Refund).where(Refund.id == refund_id, Refund.user_id == user.id))
    ).scalar_one_or_none()
    if not refund:
        raise NotFoundError("Refund not found")
    result = await db.execute(select(RefundMatch).where(RefundMatch.refund_id == refund.id))
    return list(result.scalars().all())


async def confirm_refund_match(
    db: AsyncSession, user: User, refund_id: UUID, payload: ConfirmMatchRequest
) -> RefundMatch:
    refund = (
        await db.execute(select(Refund).where(Refund.id == refund_id, Refund.user_id == user.id))
    ).scalar_one_or_none()
    if not refund:
        raise NotFoundError("Refund not found")

    match = (
        await db.execute(
            select(RefundMatch).where(
                RefundMatch.id == payload.match_id, RefundMatch.refund_id == refund.id
            )
        )
    ).scalar_one_or_none()
    if not match:
        raise NotFoundError("Match not found")

    if payload.approve:
        match.verification_status = "CONFIRMED"
        refund.status = (
            "RECONCILED"
            if match.matched_amount_minor >= refund.expected_amount_minor
            else "PARTIALLY_CREDITED"
        )
    else:
        match.verification_status = "REJECTED"

    await db.commit()
    await db.refresh(match)
    return match
