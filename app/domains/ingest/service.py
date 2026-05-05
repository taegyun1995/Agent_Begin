from fastapi import UploadFile

from app.config import settings
from app.core import llm
from app.domains.ingest.pipeline.chunk import ChunkStrategySelector
from app.domains.ingest.pipeline.loader import LoadedDocument, Loader
from app.domains.ingest.pipeline.preprocess import PreprocessStrategy
from app.domains.ingest.repository import ChunkRepository, DocumentRepository


class IngestService:
    def __init__(
        self,
        plain_loader: Loader,
        file_loader: Loader,
        preprocessor: PreprocessStrategy,
        chunk_selector: ChunkStrategySelector,
        document_repository: DocumentRepository,
        chunk_repository: ChunkRepository,
    ):
        self.plain_loader = plain_loader
        self.file_loader = file_loader
        self.preprocessor = preprocessor
        self.chunk_selector = chunk_selector
        self.document_repository = document_repository
        self.chunk_repository = chunk_repository

    def ingest_text(self, text: str) -> dict:
        return self._ingest(self.plain_loader.load(text))

    def ingest_file(self, file: UploadFile) -> dict:
        return self._ingest(self.file_loader.load(file))

    def _ingest(self, doc: LoadedDocument) -> dict:
        text = self.preprocessor.process(doc.text)
        chunker = self.chunk_selector.select(text, doc.source_type, doc.file_ext)
        chunks = chunker.chunk(text)

        # 임베딩을 DB INSERT 전에 호출 — 실패 시 orphan document 방지
        # (가장 흔한 실패 모드: Ollama 일시 장애)
        embeddings = llm.embed(chunks)

        # documents 먼저 → 받은 id로 chunks 묶음
        # plain은 raw_text 저장 / text_file은 file_path만 저장 (원본은 uploads/에 있음)
        raw_text = doc.text if doc.source_type == "plain" else None
        document_id = self.document_repository.save(
            source_type=doc.source_type,
            file_path=doc.file_path,
            raw_text=raw_text,
        )
        self.chunk_repository.save(
            document_id=document_id,
            chunks=chunks,
            embeddings=embeddings,
            embed_model=settings.embed_model,
            source_type=doc.source_type,
        )

        return {"document_id": document_id, "chunk_count": len(chunks)}
