from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analysis import CandidateAnalysis, CandidateJobMatch


async def upsert_candidate_analysis(
    db: AsyncSession,
    *,
    candidate_id: int,
    skills: list[str],
    score_1_to_10: int,
    experience_level: str,
    suggested_roles: list[str],
    summary: str | None,
    raw: dict,
) -> CandidateAnalysis:
    res = await db.execute(
        select(CandidateAnalysis).where(CandidateAnalysis.candidate_id == candidate_id)
    )
    existing = res.scalar_one_or_none()
    if existing:
        existing.skills = skills
        existing.score_1_to_10 = score_1_to_10
        existing.experience_level = experience_level
        existing.suggested_roles = suggested_roles
        existing.summary = summary
        existing.raw = raw
        await db.commit()
        await db.refresh(existing)
        return existing

    analysis = CandidateAnalysis(
        candidate_id=candidate_id,
        skills=skills,
        score_1_to_10=score_1_to_10,
        experience_level=experience_level,
        suggested_roles=suggested_roles,
        summary=summary,
        raw=raw,
    )
    db.add(analysis)
    await db.commit()
    await db.refresh(analysis)
    return analysis


async def create_match(
    db: AsyncSession,
    *,
    candidate_id: int,
    job_id: int,
    match_score_1_to_100: int,
    rationale: str | None,
) -> CandidateJobMatch:
    match = CandidateJobMatch(
        candidate_id=candidate_id,
        job_id=job_id,
        match_score_1_to_100=match_score_1_to_100,
        rationale=rationale,
    )
    db.add(match)
    await db.commit()
    await db.refresh(match)
    return match
 
