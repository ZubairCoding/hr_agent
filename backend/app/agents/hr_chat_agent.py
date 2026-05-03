from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.ai_service import AIService
from app.services.rag_service import rag_answer


class HRChatAgent:
    """HR assistant backed by RAG (pgvector + hybrid retrieval)."""

    def __init__(self, ai: AIService | None = None):
        self.ai = ai or AIService()

    async def answer(
        self,
        *,
        message: str,
        history_snippet: str | None,
        db: AsyncSession,
        redis: Redis,
    ) -> tuple[str, list[dict]]:
        q = message.strip()
        if history_snippet:
            q = f"{history_snippet}\n\nLatest question: {message}"[:8000]
        return await rag_answer(db, redis, question=q, ai=self.ai)
