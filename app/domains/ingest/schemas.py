"""인제스트 도메인 API DTO.

FastAPI가 요청/응답 검증 + OpenAPI 문서 생성에 사용.
"""
from pydantic import BaseModel


class IngestRequest(BaseModel):
    text: str


class IngestResponse(BaseModel):
    document_id: str  # ES UUID
    chunk_count: int
