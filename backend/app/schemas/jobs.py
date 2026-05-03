from datetime import datetime

from pydantic import BaseModel, Field


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str | None = None
    requirements_text: str = Field(min_length=20)


class JobOut(BaseModel):
    id: int
    title: str
    description: str | None = None
    requirements_text: str
    created_at: datetime

    model_config = {"from_attributes": True}
 
