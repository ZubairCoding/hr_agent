import json

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.matching_agent import MatchingAgent
from app.models.candidate import Candidate
from app.models.job import JobPosting
from app.services.analysis import create_match


async def match_candidate_to_job(
    db: AsyncSession,
    redis: Redis,
    *,
    candidate: Candidate,
    job: JobPosting,
) -> dict:
    cache_key = f"hr_agent:match:v2:{candidate.id}:{job.id}"
    cached = await redis.get(cache_key)
    if cached:
        return json.loads(cached)

    agent = MatchingAgent()
    screening_summary = None
    if candidate.analysis:
        screening_summary = candidate.analysis.summary
    result = await agent.match(
        candidate_cv=candidate.cv_text or "",
        job_requirements=job.requirements_text,
        screening_summary=screening_summary,
    )

    rationale = result.explanation or ""
    await create_match(
        db,
        candidate_id=candidate.id,
        job_id=job.id,
        match_score_1_to_100=int(result.match_score),
        rationale=rationale,
    )
    out = {
        **result.model_dump(),
        "match_score_1_to_100": int(result.match_score),
        "rationale": result.explanation,
    }
    await redis.setex(cache_key, 600, json.dumps(out))
    return out
 
