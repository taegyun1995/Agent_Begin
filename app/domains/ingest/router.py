from fastapi import APIRouter, UploadFile

from app.config import settings
from app.domains.ingest.pipeline.chunk import (
    ChunkStrategySelector,
    FixedChunker,
    OverlapChunker,
    ParagraphChunker,
)
from app.domains.ingest.pipeline.loader import FileLoader, PlainLoader
from app.domains.ingest.pipeline.preprocess import WhitespacePreprocessor
from app.domains.ingest.repository import ChunkRepository, DocumentRepository
from app.domains.ingest.schemas import IngestRequest, IngestResponse
from app.domains.ingest.service import IngestService

router = APIRouter()

# Phase 2: 모듈 레벨 싱글톤. 테스트 mocking 필요해지면 FastAPI Depends()로 교체.
_service = IngestService(
    plain_loader=PlainLoader(),
    file_loader=FileLoader(uploads_dir=settings.uploads_dir),
    preprocessor=WhitespacePreprocessor(),
    chunk_selector=ChunkStrategySelector(
        fixed=FixedChunker(),
        overlap=OverlapChunker(),
        paragraph=ParagraphChunker(),
    ),
    document_repository=DocumentRepository(),
    chunk_repository=ChunkRepository(),
)


@router.post("/ingest", response_model=IngestResponse)
def ingest_text(request: IngestRequest):
    return _service.ingest_text(request.text)


@router.post("/ingest/file", response_model=IngestResponse)
def ingest_file(file: UploadFile):
    return _service.ingest_file(file)
