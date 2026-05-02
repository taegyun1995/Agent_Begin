import re

from app.core import llm
from app.domains.ingest.pipeline.loader import Loader
from app.domains.ingest.repository import ChunkRepository

# 청킹 설정 (Phase 1 하드코딩 — Commit 3에서 Strategy로 분리)
CHUNK_SIZE = 500
OVERLAP = 50


class IngestService:
    def __init__(self, loader: Loader, repository: ChunkRepository):
        self.loader = loader
        self.repository = repository

    def ingest(self, source: str) -> dict:
        doc = self.loader.load(source)
        text = self._preprocess(doc.text)
        chunks = self._chunk(text)
        embeddings = llm.embed(chunks)
        self.repository.save(chunks, embeddings)
        return {"chunk_count": len(chunks)}

    @staticmethod
    def _preprocess(text: str) -> str:
        text = text.strip()
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        return text

    @staticmethod
    def _chunk(text: str) -> list[str]:
        # OverlapChunker: chunk_size 간격으로 자르되 overlap만큼 겹치게
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + CHUNK_SIZE, len(text))
            chunks.append(text[start:end])
            if end == len(text):
                break
            start += CHUNK_SIZE - OVERLAP
        return chunks
