from datetime import datetime
 
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
 
from app.models.base import Base
 
 
class CandidateAnalysis(Base):
    __tablename__ = "candidate_analyses"
 
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), unique=True
    )
 
    skills: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default="[]")
    score_1_to_10: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    experience_level: Mapped[str] = mapped_column(String(64), nullable=False, server_default="unknown")
    suggested_roles: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default="[]")
    summary: Mapped[str | None] = mapped_column(Text)
    raw: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="{}")
 
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
 
    candidate = relationship("Candidate", back_populates="analysis")
 
 
class CandidateJobMatch(Base):
    __tablename__ = "candidate_job_matches"
 
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), index=True
    )
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
 
    match_score_1_to_100: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    rationale: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
 
    job = relationship("JobPosting", back_populates="matches")
    candidate = relationship("Candidate", back_populates="matches")
 
