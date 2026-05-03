from datetime import datetime
 
from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
 
from app.models.base import Base
 
 
class Candidate(Base):
    __tablename__ = "candidates"
 
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), index=True)
    phone: Mapped[str | None] = mapped_column(String(50))
    cv_text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
 
    analysis = relationship(
        "CandidateAnalysis",
        back_populates="candidate",
        uselist=False,
        lazy="selectin",
    )
    matches = relationship("CandidateJobMatch", back_populates="candidate")
 
