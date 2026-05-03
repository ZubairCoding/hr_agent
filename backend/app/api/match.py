from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_hr_user
from app.db.redis import get_redis
from app.db.session import get_db
from app.schemas.agent import MatchRequest, MatchResponse
from app.services.candidates import get_candidate
from app.services.email_tasks import enqueue_match_notification
from app.services.jobs import get_job
from app.services.matching import match_candidate_to_job

router = APIRouter(dependencies=[Depends(require_hr_user)])


@router.post("/match", response_model=MatchResponse)
async def match(
    payload: MatchRequest,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    candidate = await get_candidate(db, payload.candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    job = await get_job(db, payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    redis = await get_redis()
    out = await match_candidate_to_job(db, redis, candidate=candidate, job=job)
    if candidate.email:
        enqueue_match_notification(
            background,
            to_email=candidate.email,
            subject=f"Match result: {job.title}",
            body=f"Score {out.get('match_score')}/100 — {out.get('explanation', '')}",
        )
    return MatchResponse(
        match_score_1_to_100=int(out["match_score_1_to_100"]),
        rationale=out.get("rationale"),
        fits=out.get("fits"),
        strengths=out.get("strengths"),
        gaps=out.get("gaps"),
    )
