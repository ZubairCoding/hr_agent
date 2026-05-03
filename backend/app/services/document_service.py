import re
from pathlib import Path

import fitz  # PyMuPDF
import tiktoken
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.settings import settings
from app.models.rag import RagChunk, RagDocument
from app.services.embedding_service import EmbeddingService


def _sanitize_text(s: str) -> str:
    s = s.replace("\x00", "")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    return s.strip()


def extract_text_from_bytes(*, data: bytes, filename: str, mime_type: str) -> str:
    lower = filename.lower()
    if lower.endswith(".txt") or mime_type == "text/plain":
        return _sanitize_text(data.decode("utf-8", errors="replace"))
    if lower.endswith(".pdf") or mime_type == "application/pdf":
        doc = fitz.open(stream=data, filetype="pdf")
        parts: list[str] = []
        for page in doc:
            parts.append(page.get_text() or "")
        doc.close()
        return _sanitize_text("\n".join(parts))
    raise ValueError("Unsupported document type")


def chunk_text_by_tokens(text: str, *, encoding_name: str = "cl100k_base") -> list[str]:
    enc = tiktoken.get_encoding(encoding_name)
    tokens = enc.encode(text)
    size = max(1, settings.rag_chunk_tokens)
    overlap = max(0, min(settings.rag_chunk_overlap, size - 1))
    step = size - overlap
    chunks: list[str] = []
    for start in range(0, len(tokens), step):
        piece = tokens[start : start + size]
        if not piece:
            break
        chunks.append(enc.decode(piece))
        if start + size >= len(tokens):
            break
    return [c.strip() for c in chunks if c.strip()]


async def ingest_document(
    db: AsyncSession,
    *,
    filename: str,
    mime_type: str,
    raw_bytes: bytes,
    doc_type: str,
    uploaded_by_id: int | None,
    embedder: EmbeddingService | None = None,
    redis: Redis | None = None,
) -> RagDocument:
    embedder = embedder or EmbeddingService()
    text = extract_text_from_bytes(data=raw_bytes, filename=filename, mime_type=mime_type)
    if not text:
        raise ValueError("No extractable text in document")

    chunks = chunk_text_by_tokens(text)
    if not chunks:
        raise ValueError("Document produced no chunks")

    embeddings = await embedder.embed_texts(chunks)
    if len(embeddings) != len(chunks):
        raise RuntimeError("Embedding batch size mismatch")

    doc = RagDocument(
        filename=filename,
        mime_type=mime_type,
        doc_type=doc_type or "general",
        content=text,
        uploaded_by_id=uploaded_by_id,
    )
    db.add(doc)
    await db.flush()

    for idx, (chunk, emb) in enumerate(zip(chunks, embeddings, strict=True)):
        db.add(
            RagChunk(
                document_id=doc.id,
                chunk_index=idx,
                content=chunk,
                embedding=emb,
            )
        )

    await db.commit()
    await db.refresh(doc)
    if redis is not None:
        await redis.incr("hr_agent:rag:ver")
    return doc


def safe_filename(name: str) -> str:
    base = Path(name).name
    if not base or base in (".", ".."):
        return "upload.bin"
    return base[:512]
