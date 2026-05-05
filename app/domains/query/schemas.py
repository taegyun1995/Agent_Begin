"""쿼리 도메인 API DTO.

FastAPI가 요청/응답 검증 + OpenAPI 문서 생성에 사용.
"""
from pydantic import BaseModel


class QueryRequest(BaseModel):
    query: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[str]
