from fastapi import APIRouter

from app.domains.ingest.pipeline.chunk import (
    ChunkStrategySelector,
    FixedChunker,
    OverlapChunker,
    ParagraphChunker,
)
from app.domains.ingest.pipeline.loader import PlainLoader
from app.domains.ingest.pipeline.preprocess import WhitespacePreprocessor
from app.domains.ingest.repository import ChunkRepository
from app.domains.ingest.schemas import IngestRequest, IngestResponse
from app.domains.ingest.service import IngestService

router = APIRouter()

# Phase 2: 모듈 레벨 싱글톤. 테스트 mocking 필요해지면 FastAPI Depends()로 교체.
_service = IngestService(
    loader=PlainLoader(),
    preprocessor=WhitespacePreprocessor(),
    chunk_selector=ChunkStrategySelector(
        fixed=FixedChunker(),
        overlap=OverlapChunker(),
        paragraph=ParagraphChunker(),
    ),
    repository=ChunkRepository(),
)


@router.post("/ingest", response_model=IngestResponse)
def ingest(request: IngestRequest):
    return _service.ingest(request.text)
