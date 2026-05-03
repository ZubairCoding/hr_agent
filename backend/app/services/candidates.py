from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.candidate import Candidate


async def create_candidate(
    db: AsyncSession,
    *,
    full_name: str,
    email: str | None,
    phone: str | None,
    cv_text: str | None,
) -> Candidate:
    candidate = Candidate(full_name=full_name, email=email, phone=phone, cv_text=cv_text)
    db.add(candidate)
    await db.commit()
    await db.refresh(candidate)
    return candidate


async def list_candidates(db: AsyncSession) -> list[Candidate]:
    res = await db.execute(
        select(Candidate).options(selectinload(Candidate.analysis)).order_by(Candidate.id.desc())
    )
    return list(res.scalars().all())


async def get_candidate(db: AsyncSession, candidate_id: int) -> Candidate | None:
    res = await db.execute(
        select(Candidate)
        .options(selectinload(Candidate.analysis))
        .where(Candidate.id == candidate_id)
    )
    return res.scalar_one_or_none()


async def update_candidate_cv(db: AsyncSession, candidate: Candidate, cv_text: str) -> Candidate:
    candidate.cv_text = cv_text
    await db.commit()
    await db.refresh(candidate)
    return candidate
 
