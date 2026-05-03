from pydantic import BaseModel, Field


class RagChunkSource(BaseModel):
    chunk_id: int
    document_id: int
    chunk_index: int
    content: str
    filename: str
    doc_type: str
    score: float


class RagQueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    top_k: int | None = Field(default=None, ge=1, le=50)
    doc_type: str | None = Field(default=None, max_length=64)
    hybrid: bool = True


class RagQueryResponse(BaseModel):
    answer: str
    sources: list[RagChunkSource]


class DocumentUploadResponse(BaseModel):
    id: int
    filename: str
    doc_type: str
    mime_type: str
    chunk_count: int
    message: str = "Document ingested and embedded."
