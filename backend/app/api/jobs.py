from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_hr_user
from app.db.session import get_db
from app.schemas.jobs import JobCreate, JobOut
from app.services.jobs import create_job, list_jobs

router = APIRouter(dependencies=[Depends(require_hr_user)])


@router.post("", response_model=JobOut, status_code=201)
async def create(payload: JobCreate, db: AsyncSession = Depends(get_db)):
    return await create_job(
        db,
        title=payload.title,
        description=payload.description,
        requirements_text=payload.requirements_text,
    )


@router.get("", response_model=list[JobOut])
async def list_all(db: AsyncSession = Depends(get_db)):
    return await list_jobs(db)
