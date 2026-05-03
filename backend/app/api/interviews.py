from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.interview_agent import InterviewAgent
from app.core.deps import require_hr_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.agent import InterviewGenerateRequest
from app.schemas.interview import InterviewOut
from app.services.candidates import get_candidate
from app.services.interviews import save_interview
from app.services.jobs import get_job

router = APIRouter(dependencies=[Depends(require_hr_user)])


@router.post("/generate", response_model=InterviewOut, status_code=201)
async def generate(
    payload: InterviewGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_hr_user),
):
    job_req = None
    highlights = None
    jid = payload.job_id
    cid = payload.candidate_id
    role_title = payload.role_title
    if jid:
        job = await get_job(db, jid)
        if not job:
            raise HTTPException(404, "Job not found")
        job_req = job.requirements_text
        role_title = role_title or job.title
    if cid:
        cand = await get_candidate(db, cid)
        if not cand:
            raise HTTPException(404, "Candidate not found")
        if cand.analysis:
            highlights = cand.analysis.summary

    if not role_title:
        raise HTTPException(400, "role_title or job_id is required")

    agent = InterviewAgent()
    questions = await agent.generate_questions(
        role_title=role_title,
        job_requirements=job_req,
        candidate_highlights=highlights,
    )
    row = await save_interview(
        db,
        user_id=user.id,
        role_title=role_title,
        questions=questions,
        candidate_id=cid,
        job_id=jid,
    )
    return row
