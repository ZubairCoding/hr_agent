from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class CandidateCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr | None = None
    phone: str | None = None
    cv_text: str | None = None


class CandidateAnalysisOut(BaseModel):
    skills: list[str]
    score_1_to_10: int
    experience_level: str
    suggested_roles: list[str]
    summary: str | None = None

    model_config = {"from_attributes": True}


class CandidateOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr | None = None
    phone: str | None = None
    cv_text: str | None = None
    created_at: datetime
    analysis: CandidateAnalysisOut | None = None

    model_config = {"from_attributes": True}


class CVUpload(BaseModel):
    cv_text: str = Field(min_length=30)
 
