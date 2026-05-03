from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_hr_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.candidates import CVUpload, CandidateCreate, CandidateOut
from app.services.candidates import (
    create_candidate,
    get_candidate,
    list_candidates,
    update_candidate_cv,
)
from app.services.cv_processing import enqueue_cv_analysis

router = APIRouter(dependencies=[Depends(require_hr_user)])


@router.post("", response_model=CandidateOut, status_code=201)
async def create(
    payload: CandidateCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_hr_user),  # noqa: ARG001
):
    return await create_candidate(
        db,
        full_name=payload.full_name,
        email=str(payload.email) if payload.email else None,
        phone=payload.phone,
        cv_text=payload.cv_text,
    )


@router.get("", response_model=list[CandidateOut])
async def list_all(db: AsyncSession = Depends(get_db)):
    return await list_candidates(db)


@router.post("/{candidate_id}/cv", response_model=CandidateOut)
async def upload_cv(
    candidate_id: int,
    payload: CVUpload,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    candidate = await get_candidate(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    candidate = await update_candidate_cv(db, candidate, payload.cv_text)
    enqueue_cv_analysis(background, candidate_id=candidate.id)
    return candidate
