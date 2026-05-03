from pydantic import BaseModel, Field

from app.schemas.rag import RagChunkSource


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = Field(default=None, max_length=64)


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    sources: list[RagChunkSource] = Field(default_factory=list)


class MatchRequest(BaseModel):
    candidate_id: int
    job_id: int


class MatchResponse(BaseModel):
    match_score_1_to_100: int
    rationale: str | None = None
    fits: bool | None = None
    strengths: list[str] | None = None
    gaps: list[str] | None = None


class OrchestrateRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    session_id: str | None = Field(default=None, max_length=64)
    candidate_id: int | None = None
    job_id: int | None = None


class OrchestrateResponse(BaseModel):
    session_id: str
    plan: dict
    steps: dict
    summary_text: str


class InterviewGenerateRequest(BaseModel):
    role_title: str | None = Field(default=None, max_length=255)
    job_id: int | None = None
    candidate_id: int | None = None

