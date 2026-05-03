from app.core import llm
from app.domains.ingest.pipeline.chunk import ChunkStrategySelector
from app.domains.ingest.pipeline.loader import Loader
from app.domains.ingest.pipeline.preprocess import PreprocessStrategy
from app.domains.ingest.repository import ChunkRepository


class IngestService:
    def __init__(
        self,
        loader: Loader,
        preprocessor: PreprocessStrategy,
        chunk_selector: ChunkStrategySelector,
        repository: ChunkRepository,
    ):
        self.loader = loader
        self.preprocessor = preprocessor
        self.chunk_selector = chunk_selector
        self.repository = repository

    def ingest(self, source: str) -> dict:
        doc = self.loader.load(source)
        text = self.preprocessor.process(doc.text)
        chunker = self.chunk_selector.select(text, doc.source_type, doc.file_ext)
        chunks = chunker.chunk(text)
        embeddings = llm.embed(chunks)
        self.repository.save(chunks, embeddings)
        return {"chunk_count": len(chunks)}
