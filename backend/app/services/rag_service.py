from __future__ import annotations

import hashlib
import json
from typing import Any

from redis.asyncio import Redis
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.ai_service import AIService
from app.core.settings import settings
from app.models.rag import RagChunk, RagDocument
from app.services.embedding_service import EmbeddingService

RAG_SYSTEM = (
    "You are an HR assistant. Answer ONLY using the provided context.\n"
    'If answer is not in the context, say "I don\'t know".'
)


def _cache_key(prefix: str, payload: dict[str, Any]) -> str:
    h = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return f"hr_agent:{prefix}:{h}"


def _vector_literal(embedding: list[float]) -> str:
    return "[" + ",".join(str(float(x)) for x in embedding) + "]"


def _reciprocal_rank_fusion(rank_lists: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    scores: dict[int, float] = {}
    for ids in rank_lists:
        for rank, chunk_id in enumerate(ids, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: -x[1])


async def retrieve_chunks(
    db: AsyncSession,
    redis: Redis,
    *,
    question: str,
    top_k: int | None = None,
    doc_type: str | None = None,
    hybrid: bool = True,
) -> tuple[list[dict[str, Any]], str]:
    top_k = top_k or settings.rag_top_k
    qnorm = question.strip()
    ver_raw = await redis.get("hr_agent:rag:ver")
    cache_ver = int(ver_raw) if ver_raw else 0
    cache_payload: dict[str, Any] = {
        "v": cache_ver,
        "q": qnorm.lower()[:4000],
        "k": top_k,
        "dt": doc_type or "",
        "h": hybrid,
    }
    key = _cache_key("rag_retrieve", cache_payload)
    cached = await redis.get(key)
    if cached:
        data = json.loads(cached)
        return data["chunks"], data["context_text"]

    embedder = EmbeddingService()
    qemb = await embedder.embed_query(qnorm)
    vec_lit = _vector_literal(qemb)
    lim = max(top_k * 5, 24)

    vec_sql = text(
        """
        SELECT c.id, c.document_id, c.chunk_index, c.content, d.filename, d.doc_type,
               (c.embedding <=> CAST(:qemb AS vector)) AS distance
        FROM rag_chunks c
        JOIN rag_documents d ON d.id = c.document_id
        WHERE (:doc_type IS NULL OR d.doc_type = :doc_type)
        ORDER BY c.embedding <=> CAST(:qemb AS vector)
        LIMIT :lim
        """
    )
    rvec = await db.execute(
        vec_sql, {"qemb": vec_lit, "doc_type": doc_type, "lim": lim}
    )
    vec_rows = list(rvec.mappings().all())
    vec_ids = [int(r["id"]) for r in vec_rows]

    fts_ids: list[int] = []
    if hybrid and qnorm:
        fts_sql = text(
            """
            SELECT c.id, ts_rank_cd(c.content_tsv, plainto_tsquery('english', :q)) AS rank
            FROM rag_chunks c
            JOIN rag_documents d ON d.id = c.document_id
            WHERE c.content_tsv @@ plainto_tsquery('english', :q)
              AND (:doc_type IS NULL OR d.doc_type = :doc_type)
            ORDER BY rank DESC
            LIMIT :lim
            """
        )
        rfts = await db.execute(fts_sql, {"q": qnorm, "doc_type": doc_type, "lim": lim})
        fts_ids = [int(r["id"]) for r in rfts.mappings().all()]

    if hybrid and fts_ids:
        fused = _reciprocal_rank_fusion([vec_ids, fts_ids])
        ordered_ids = [i for i, _ in fused[: max(top_k * 4, top_k)]]
    else:
        ordered_ids = vec_ids

    by_id: dict[int, dict[str, Any]] = {int(r["id"]): dict(r) for r in vec_rows}
    missing = [i for i in ordered_ids if i not in by_id]
    if missing:
        res = await db.execute(
            select(RagChunk, RagDocument)
            .join(RagDocument, RagDocument.id == RagChunk.document_id)
            .where(RagChunk.id.in_(missing))
        )
        for chunk, doc in res.all():
            by_id[chunk.id] = {
                "id": chunk.id,
                "document_id": chunk.document_id,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "filename": doc.filename,
                "doc_type": doc.doc_type,
                "distance": 1.0,
            }

    chunks_out: list[dict[str, Any]] = []
    seen: set[int] = set()
    for cid in ordered_ids:
        if cid in seen:
            continue
        seen.add(cid)
        row = by_id.get(cid)
        if not row:
            continue
        dist = float(row.get("distance") or 0.0)
        score = max(0.0, min(1.0, 1.0 - dist))
        chunks_out.append(
            {
                "chunk_id": int(row["id"]),
                "document_id": int(row["document_id"]),
                "chunk_index": int(row["chunk_index"]),
                "content": str(row["content"])[:4000],
                "filename": str(row["filename"]),
                "doc_type": str(row["doc_type"]),
                "score": round(score, 6),
            }
        )
        if len(chunks_out) >= top_k:
            break

    context_parts: list[str] = []
    if settings.company_policy_context.strip():
        context_parts.append(
            "[static] Company policy context (admin-configured):\n"
            + settings.company_policy_context.strip()
        )
    for i, ch in enumerate(chunks_out, start=1):
        context_parts.append(
            f"[{i}] (doc_id={ch['document_id']}, chunk={ch['chunk_index']}, "
            f"file={ch['filename']}, type={ch['doc_type']})\n{ch['content']}"
        )
    context_text = "\n\n".join(context_parts) if context_parts else "(no context retrieved)"

    payload = {"chunks": chunks_out, "context_text": context_text}
    await redis.setex(key, settings.rag_cache_ttl_seconds, json.dumps(payload))
    return chunks_out, context_text


async def rag_answer(
    db: AsyncSession,
    redis: Redis,
    *,
    question: str,
    top_k: int | None = None,
    doc_type: str | None = None,
    hybrid: bool = True,
    ai: AIService | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    chunks, context = await retrieve_chunks(
        db,
        redis,
        question=question,
        top_k=top_k,
        doc_type=doc_type,
        hybrid=hybrid,
    )
    user_block = f"CONTEXT:\n{context}\n\nUSER QUESTION:\n{question}"
    answer = await (ai or AIService()).generate_text(
        system=RAG_SYSTEM, user=user_block, temperature=0.0
    )
    return answer, chunks
