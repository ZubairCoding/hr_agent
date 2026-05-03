import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.hr_chat_agent import HRChatAgent
from app.agents.orchestrator import Orchestrator
from app.agents.ai_service import AIService
from app.core.deps import require_hr_user
from app.db.redis import get_redis
from app.db.session import SessionLocal, get_db
from app.models.user import User
from app.schemas.agent import (
    ChatRequest,
    ChatResponse,
    OrchestrateRequest,
    OrchestrateResponse,
)
from app.schemas.rag import RagChunkSource
from app.services.chat_memory import append_message, new_session_id, recent_history
from app.services.rag_service import RAG_SYSTEM, retrieve_chunks

router = APIRouter(dependencies=[Depends(require_hr_user)])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_hr_user),
):
    session_id = payload.session_id or new_session_id()
    hist = await recent_history(db, user_id=user.id, session_id=session_id, limit=0)
    await append_message(db, user_id=user.id, session_id=session_id, role="user", content=payload.message)
    redis = await get_redis()
    agent = HRChatAgent()
    reply, raw_sources = await agent.answer(
        message=payload.message,
        history_snippet=hist or None,
        db=db,
        redis=redis,
    )
    sources = [RagChunkSource.model_validate(s) for s in raw_sources]
    await append_message(
        db,
        user_id=user.id,
        session_id=session_id,
        role="assistant",
        content=reply,
        extra={"sources": [s.model_dump() for s in sources]},
    )
    return ChatResponse(reply=reply, session_id=session_id, sources=sources)


@router.post("/chat/stream")
async def chat_stream(
    payload: ChatRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_hr_user),
):
    session_id = payload.session_id or new_session_id()
    hist = await recent_history(db, user_id=user.id, session_id=session_id, limit=0)
    await append_message(db, user_id=user.id, session_id=session_id, role="user", content=payload.message)
    redis = await get_redis()

    q = payload.message.strip()
    if hist:
        q = f"{hist}\n\nLatest question: {payload.message}"[:8000]

    chunks, context = await retrieve_chunks(db, redis, question=q)
    user_block = f"CONTEXT:\n{context}\n\nUSER QUESTION:\n{payload.message}"
    ai = AIService()

    uid = user.id

    async def events():
        pieces: list[str] = []
        try:
            async for piece in ai.generate_text_stream(system=RAG_SYSTEM, user=user_block, temperature=0.0):
                pieces.append(piece)
                yield f"data: {json.dumps({'type': 'token', 'text': piece})}\n\n"
            full = "".join(pieces)
            async with SessionLocal() as db_stream:
                await append_message(
                    db_stream,
                    user_id=uid,
                    session_id=session_id,
                    role="assistant",
                    content=full,
                    extra={"sources": chunks, "streamed": True},
                )
            yield f"data: {json.dumps({'type': 'done', 'session_id': session_id, 'sources': chunks})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'detail': str(e)})}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/orchestrate", response_model=OrchestrateResponse)
async def orchestrate(
    payload: OrchestrateRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_hr_user),
):
    session_id = payload.session_id or new_session_id()
    hist = await recent_history(db, user_id=user.id, session_id=session_id, limit=16)
    await append_message(db, user_id=user.id, session_id=session_id, role="user", content=payload.message)

    redis = await get_redis()
    orch = Orchestrator(db, redis)
    result = await orch.run(
        user_message=payload.message,
        candidate_id=payload.candidate_id,
        job_id=payload.job_id,
        history_snippet=hist or None,
    )
    summary = result.get("summary_text") or ""
    await append_message(
        db,
        user_id=user.id,
        session_id=session_id,
        role="assistant",
        content=summary,
        extra={"plan": result.get("plan"), "steps": list(result.get("steps", {}).keys())},
    )
    return OrchestrateResponse(
        session_id=session_id,
        plan=result["plan"],
        steps=result["steps"],
        summary_text=summary,
    )
