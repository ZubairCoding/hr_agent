from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import JobPosting


async def create_job(
    db: AsyncSession,
    *,
    title: str,
    description: str | None,
    requirements_text: str,
) -> JobPosting:
    job = JobPosting(title=title, description=description, requirements_text=requirements_text)
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return job


async def list_jobs(db: AsyncSession) -> list[JobPosting]:
    res = await db.execute(select(JobPosting).order_by(JobPosting.id.desc()))
    return list(res.scalars().all())


async def get_job(db: AsyncSession, job_id: int) -> JobPosting | None:
    res = await db.execute(select(JobPosting).where(JobPosting.id == job_id))
    return res.scalar_one_or_none()
 
