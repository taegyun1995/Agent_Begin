from pydantic import BaseModel


class IngestRequest(BaseModel):
    text: str


class IngestResponse(BaseModel):
    document_id: str  # ES UUID
    chunk_count: int
