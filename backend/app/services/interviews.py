from sqlalchemy.ext.asyncio import AsyncSession

from app.models.interview import Interview


async def save_interview(
    db: AsyncSession,
    *,
    user_id: int | None,
    role_title: str,
    questions: dict,
    candidate_id: int | None = None,
    job_id: int | None = None,
    notes: str | None = None,
) -> Interview:
    row = Interview(
        user_id=user_id,
        candidate_id=candidate_id,
        job_id=job_id,
        role_title=role_title,
        questions=questions,
        notes=notes,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row
