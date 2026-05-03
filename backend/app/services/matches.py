from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.analysis import CandidateJobMatch


async def list_matches(db: AsyncSession, limit: int = 100) -> list[CandidateJobMatch]:
    res = await db.execute(
        select(CandidateJobMatch)
        .options(
            selectinload(CandidateJobMatch.job),
            selectinload(CandidateJobMatch.candidate),
        )
        .order_by(CandidateJobMatch.id.desc())
        .limit(limit)
    )
    return list(res.scalars().all())
