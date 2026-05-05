"""인제스트 도메인 HTTP 진입점.

- POST /ingest      : 텍스트 인제스트 (JSON)
- POST /ingest/file : 파일 업로드 인제스트 (multipart, 인코딩 자동 감지)

IngestService를 모듈 레벨로 조립 (Loader/Preprocess/Selector/Repository DI).
서비스 내부 구조는 모르고 메서드만 호출.
"""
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

# 모듈 레벨 싱글톤. 테스트 mocking 필요해지면 FastAPI Depends()로 교체.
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
