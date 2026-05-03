from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_hr_user
from app.db.redis import get_redis
from app.db.session import get_db
from app.schemas.rag import RagChunkSource, RagQueryRequest, RagQueryResponse
from app.services.rag_service import rag_answer

router = APIRouter(dependencies=[Depends(require_hr_user)])


@router.post("/query", response_model=RagQueryResponse)
async def rag_query(payload: RagQueryRequest, db: AsyncSession = Depends(get_db)):
    redis = await get_redis()
    answer, sources = await rag_answer(
        db,
        redis,
        question=payload.question,
        top_k=payload.top_k,
        doc_type=payload.doc_type,
        hybrid=payload.hybrid,
    )
    return RagQueryResponse(
        answer=answer,
        sources=[RagChunkSource.model_validate(s) for s in sources],
    )
