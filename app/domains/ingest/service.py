from fastapi import UploadFile

from app.core import llm
from app.domains.ingest.pipeline.chunk import ChunkStrategySelector
from app.domains.ingest.pipeline.loader import LoadedDocument, Loader
from app.domains.ingest.pipeline.preprocess import PreprocessStrategy
from app.domains.ingest.repository import ChunkRepository


class IngestService:
    def __init__(
        self,
        plain_loader: Loader,
        file_loader: Loader,
        preprocessor: PreprocessStrategy,
        chunk_selector: ChunkStrategySelector,
        repository: ChunkRepository,
    ):
        self.plain_loader = plain_loader
        self.file_loader = file_loader
        self.preprocessor = preprocessor
        self.chunk_selector = chunk_selector
        self.repository = repository

    def ingest_text(self, text: str) -> dict:
        return self._ingest(self.plain_loader.load(text))

    def ingest_file(self, file: UploadFile) -> dict:
        return self._ingest(self.file_loader.load(file))

    def _ingest(self, doc: LoadedDocument) -> dict:
        text = self.preprocessor.process(doc.text)
        chunker = self.chunk_selector.select(text, doc.source_type, doc.file_ext)
        chunks = chunker.chunk(text)
        embeddings = llm.embed(chunks)
        self.repository.save(chunks, embeddings)
        return {"chunk_count": len(chunks)}
