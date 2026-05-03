"""
Tool implementations for agents (DB-backed).
The orchestrator / agents call these as plain async functions — no OpenAI tool-calling wire format required.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.candidate import Candidate
from app.models.job import JobPosting


@dataclass
class ToolContext:
    db: AsyncSession


async def tool_get_candidate(ctx: ToolContext, candidate_id: int) -> dict | None:
    res = await ctx.db.execute(
        select(Candidate).options(selectinload(Candidate.analysis)).where(Candidate.id == candidate_id)
    )
    c = res.scalar_one_or_none()
    if not c:
        return None
    analysis = c.analysis
    return {
        "id": c.id,
        "full_name": c.full_name,
        "email": c.email,
        "cv_text": (c.cv_text or "")[:8000],
        "analysis": None
        if not analysis
        else {
            "skills": analysis.skills,
            "score_1_to_10": analysis.score_1_to_10,
            "experience_level": analysis.experience_level,
            "summary": analysis.summary,
        },
    }


async def tool_get_job(ctx: ToolContext, job_id: int) -> dict | None:
    res = await ctx.db.execute(select(JobPosting).where(JobPosting.id == job_id))
    j = res.scalar_one_or_none()
    if not j:
        return None
    return {
        "id": j.id,
        "title": j.title,
        "description": j.description,
        "requirements_text": j.requirements_text,
    }


async def tool_list_candidates(ctx: ToolContext, limit: int = 20) -> list[dict]:
    res = await ctx.db.execute(select(Candidate).order_by(Candidate.id.desc()).limit(limit))
    rows = res.scalars().all()
    return [{"id": c.id, "full_name": c.full_name, "email": c.email} for c in rows]


async def tool_list_jobs(ctx: ToolContext, limit: int = 20) -> list[dict]:
    res = await ctx.db.execute(select(JobPosting).order_by(JobPosting.id.desc()).limit(limit))
    rows = res.scalars().all()
    return [{"id": j.id, "title": j.title} for j in rows]
