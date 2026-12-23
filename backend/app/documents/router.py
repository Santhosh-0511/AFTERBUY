from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.database import get_db
from app.documents.schemas import ConfirmExtractionRequest, DocumentOut
from app.documents.service import (
    confirm_document_extraction,
    delete_document,
    get_document,
    get_document_bytes,
    list_documents,
    upload_and_extract_document,
)
from app.purchases.schemas import PurchaseItemOut
from app.users.models import User

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=list[DocumentOut])
async def get_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_documents(db, current_user)


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form(default="invoice"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await upload_and_extract_document(db, current_user, file, document_type)


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document_detail(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_document(db, current_user, document_id)


@router.get("/{document_id}/status")
async def get_document_status(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    doc = await get_document(db, current_user, document_id)
    return {
        "id": doc.id,
        "extraction_status": doc.extraction_status,
        "duplicate_of_id": doc.duplicate_of_id,
    }


@router.post(
    "/{document_id}/confirm-extraction",
    response_model=PurchaseItemOut,
    status_code=status.HTTP_201_CREATED,
)
async def confirm_extraction(
    document_id: UUID,
    payload: ConfirmExtractionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await confirm_document_extraction(db, current_user, document_id, payload)


@router.get("/{document_id}/download")
async def download_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    doc, data = await get_document_bytes(db, current_user, document_id)
    return Response(
        content=data,
        media_type=doc.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{doc.original_filename}"'},
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await delete_document(db, current_user, document_id)
