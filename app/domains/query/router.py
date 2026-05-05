"""쿼리 도메인 HTTP 진입점.

- POST /query : LangGraph 그래프 invoke → 답변 + 출처 청크 반환
"""
from fastapi import APIRouter

from app.domains.query.schemas import QueryRequest, QueryResponse
from app.domains.query.service import QueryService

router = APIRouter()

_service = QueryService()


@router.post("/query", response_model=QueryResponse)
def query(request: QueryRequest):
    return _service.query(request.query)
