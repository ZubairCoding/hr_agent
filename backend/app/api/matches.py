from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_hr_user
from app.db.session import get_db
from app.schemas.matches import MatchListItem
from app.services.matches import list_matches

router = APIRouter(dependencies=[Depends(require_hr_user)])


@router.get("", response_model=list[MatchListItem])
async def list_all(db: AsyncSession = Depends(get_db)):
    rows = await list_matches(db)
    out: list[MatchListItem] = []
    for m in rows:
        cname = m.candidate.full_name if m.candidate else "—"
        jtitle = m.job.title if m.job else "—"
        out.append(
            MatchListItem(
                id=m.id,
                candidate_id=m.candidate_id,
                job_id=m.job_id,
                match_score_1_to_100=m.match_score_1_to_100,
                rationale=m.rationale,
                created_at=m.created_at,
                candidate_name=cname,
                job_title=jtitle,
            )
        )
    return out
