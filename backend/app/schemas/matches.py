from datetime import datetime

from pydantic import BaseModel


class MatchListItem(BaseModel):
    id: int
    candidate_id: int
    job_id: int
    match_score_1_to_100: int
    rationale: str | None
    created_at: datetime
    candidate_name: str
    job_title: str

    model_config = {"from_attributes": False}
