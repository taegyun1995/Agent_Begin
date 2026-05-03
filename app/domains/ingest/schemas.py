from pydantic import BaseModel


class IngestRequest(BaseModel):
    text: str


class IngestResponse(BaseModel):
    document_id: int
    chunk_count: int
