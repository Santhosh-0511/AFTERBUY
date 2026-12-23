import hashlib
import re
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.documents.extractor import extract_text_from_bytes, parse_invoice_text
from app.documents.models import Document, DocumentExtraction, DocumentLink
from app.documents.schemas import ConfirmExtractionRequest
from app.documents.storage import delete_stored_bytes, load_bytes, store_bytes
from app.events.outbox import enqueue_outbox_event
from app.purchases.models import Order, PurchaseItem
from app.users.models import AuditLog, User

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/webp",
    "text/plain",
}
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB


async def upload_and_extract_document(
    db: AsyncSession,
    user: User,
    file: UploadFile,
    document_type: str = "invoice",
) -> Document:
    mime_type = file.content_type or "application/octet-stream"
    if mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {mime_type}",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file")
    if len(data) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds 15 MB limit",
        )

    file_hash = hashlib.sha256(data).hexdigest()

    # Duplicate detection by SHA-256 fingerprint for this user
    dup_result = await db.execute(
        select(Document)
        .where(Document.user_id == user.id, Document.file_hash == file_hash)
        .limit(1)
    )
    duplicate = dup_result.scalar_one_or_none()

    doc_id = uuid.uuid4()
    raw_name = Path(file.filename or "document").name
    safe_name = re.sub(r'["\r\n\\/]+', "_", raw_name).strip(".") or "document"
    storage_key = f"{user.id}/{doc_id}/{safe_name}"
    store_bytes(storage_key, data, mime_type)

    raw_text = extract_text_from_bytes(data, mime_type)
    extracted_fields, confidence_scores = parse_invoice_text(raw_text, safe_name)

    doc = Document(
        id=doc_id,
        user_id=user.id,
        document_type=document_type,
        storage_key=storage_key,
        original_filename=safe_name,
        file_hash=file_hash,
        mime_type=mime_type,
        file_size_bytes=len(data),
        extraction_status="EXTRACTED" if extracted_fields else "NEEDS_MANUAL_ENTRY",
        raw_text=raw_text or None,
        duplicate_of_id=duplicate.id if duplicate else None,
    )
    db.add(doc)
    await db.flush()

    extraction = DocumentExtraction(
        document_id=doc.id,
        extracted_fields=extracted_fields,
        confidence_scores=confidence_scores,
        extraction_version="deterministic-v1",
        validation_status="NEEDS_REVIEW",
    )
    db.add(extraction)

    enqueue_outbox_event(
        db,
        event_type="document.extracted",
        aggregate_type="document",
        aggregate_id=doc.id,
        user_id=user.id,
        payload={"document_id": str(doc.id), "duplicate": duplicate is not None},
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="document.uploaded",
            entity_type="document",
            entity_id=str(doc.id),
            details={"filename": safe_name, "duplicate": duplicate is not None},
        )
    )
    await db.commit()

    return await get_document(db, user, doc.id)


async def list_documents(db: AsyncSession, user: User) -> list[Document]:
    result = await db.execute(
        select(Document)
        .options(selectinload(Document.extractions))
        .where(Document.user_id == user.id)
        .order_by(Document.created_at.desc())
    )
    return list(result.scalars().all())


async def get_document(db: AsyncSession, user: User, document_id: uuid.UUID) -> Document:
    result = await db.execute(
        select(Document)
        .options(selectinload(Document.extractions))
        .where(Document.id == document_id, Document.user_id == user.id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError("Document not found")
    return doc


async def confirm_document_extraction(
    db: AsyncSession,
    user: User,
    document_id: uuid.UUID,
    payload: ConfirmExtractionRequest,
) -> PurchaseItem:
    doc = await get_document(db, user, document_id)

    order = Order(
        user_id=user.id,
        merchant_name=payload.merchant_name.strip(),
        external_order_id=payload.external_order_id,
        invoice_number=payload.invoice_number,
        order_date=payload.order_date,
        total_amount_minor=payload.total_amount_minor,
        currency=payload.currency.upper(),
        status="DELIVERED",
    )
    db.add(order)
    await db.flush()

    unit_price = payload.total_amount_minor // max(1, payload.quantity)
    item = PurchaseItem(
        user_id=user.id,
        order_id=order.id,
        product_name=payload.product_name.strip(),
        brand=payload.brand,
        model_number=payload.model_number,
        category=payload.category,
        quantity=payload.quantity,
        unit_price_minor=unit_price,
        total_price_minor=payload.total_amount_minor,
        currency=payload.currency.upper(),
        delivery_date=payload.delivery_date,
        ownership_status="ACTIVE",
    )
    db.add(item)
    await db.flush()

    db.add(DocumentLink(document_id=doc.id, entity_type="purchase_item", entity_id=item.id))
    doc.extraction_status = "CONFIRMED"
    if doc.extractions:
        doc.extractions[-1].validation_status = "CONFIRMED"
        doc.extractions[-1].extracted_fields = payload.model_dump(mode="json")

    enqueue_outbox_event(
        db,
        event_type="purchase.created",
        aggregate_type="purchase_item",
        aggregate_id=item.id,
        user_id=user.id,
        payload={"purchase_id": str(item.id), "document_id": str(doc.id)},
    )
    await db.commit()
    result = await db.execute(
        select(PurchaseItem)
        .options(selectinload(PurchaseItem.order))
        .where(PurchaseItem.id == item.id)
    )
    return result.scalar_one()


async def get_document_bytes(
    db: AsyncSession, user: User, document_id: uuid.UUID
) -> tuple[Document, bytes]:
    doc = await get_document(db, user, document_id)
    data = load_bytes(doc.storage_key)
    if data is None:
        raise NotFoundError("Document file content unavailable")
    return doc, data


async def delete_document(db: AsyncSession, user: User, document_id: uuid.UUID) -> None:
    doc = await get_document(db, user, document_id)
    delete_stored_bytes(doc.storage_key)
    await db.delete(doc)
    await db.commit()
