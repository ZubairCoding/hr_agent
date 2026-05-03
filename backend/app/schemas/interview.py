from datetime import datetime

from pydantic import BaseModel


class InterviewOut(BaseModel):
    id: int
    role_title: str
    questions: dict
    candidate_id: int | None
    job_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}
