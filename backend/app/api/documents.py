from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_hr_user
from app.core.settings import settings
from app.db.redis import get_redis
from app.db.session import get_db
from app.models.rag import RagChunk, RagDocument
from app.models.user import User
from app.schemas.rag import DocumentUploadResponse
from app.services.document_service import ingest_document, safe_filename

router = APIRouter(dependencies=[Depends(require_hr_user)])

_ALLOWED = {x.strip().lower() for x in settings.rag_allowed_extensions.split(",") if x.strip()}


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form(default="general"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_hr_user),
):
    filename = safe_filename(file.filename or "upload")
    ext = Path(filename).suffix.lower()
    if ext not in _ALLOWED:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed: {sorted(_ALLOWED)}",
        )

    max_b = settings.rag_max_upload_bytes
    data = await file.read(max_b + 1)
    if len(data) > max_b:
        raise HTTPException(
            status_code=413,
            detail=f"File too large (max {settings.rag_max_upload_mb} MB)",
        )

    mime = file.content_type or (
        "application/pdf" if ext == ".pdf" else "text/plain" if ext == ".txt" else "application/octet-stream"
    )
    if ext == ".pdf" and mime not in ("application/pdf", "application/x-pdf"):
        mime = "application/pdf"
    if ext == ".txt" and mime not in ("text/plain", "application/octet-stream"):
        mime = "text/plain"

    redis = await get_redis()
    try:
        doc = await ingest_document(
            db,
            filename=filename,
            mime_type=mime,
            raw_bytes=data,
            doc_type=doc_type.strip()[:64] or "general",
            uploaded_by_id=user.id,
            redis=redis,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    cnt = await db.scalar(
        select(func.count()).select_from(RagChunk).where(RagChunk.document_id == doc.id)
    )
    return DocumentUploadResponse(
        id=doc.id,
        filename=doc.filename,
        doc_type=doc.doc_type,
        mime_type=doc.mime_type,
        chunk_count=int(cnt or 0),
    )


@router.get("", response_model=list[dict])
async def list_documents(db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(RagDocument).order_by(RagDocument.id.desc()).limit(200))
    rows = res.scalars().all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "doc_type": d.doc_type,
            "mime_type": d.mime_type,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }
        for d in rows
    ]
