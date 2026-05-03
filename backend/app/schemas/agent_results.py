from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


ExperienceLevel = Literal["intern", "junior", "mid", "senior", "lead", "executive", "unknown"]


class ScreeningResult(BaseModel):
    score: int = Field(ge=1, le=10)
    skills: list[str]
    experience_level: ExperienceLevel
    summary: str
    suggested_roles: list[str]


class MatchResult(BaseModel):
    match_score: int = Field(ge=1, le=100)
    fits: bool
    strengths: list[str]
    gaps: list[str]
    explanation: str


class InterviewResult(BaseModel):
    behavioral: list[str]
    technical: list[str]
    notes_for_interviewer: str


class OrchestratorPlan(BaseModel):
    pipeline: list[Literal["screening", "matching", "interview", "hr_chat", "rag"]]
    candidate_id: int | None
    job_id: int | None
    role_title: str | None
    freeform_cv_text: str | None
    rag_doc_type: str | None = None


class OrchestratorResult(BaseModel):
    plan: OrchestratorPlan
    steps: dict
    summary_text: str

