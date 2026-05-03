from abc import ABC, abstractmethod

from app.core import db, llm


class RetrievalStrategy(ABC):
    # 쿼리 → 관련 청크 list 반환
    # threshold 의미는 전략마다 다름 (vector: cosine score, bm25: ts_rank, hybrid: 무시)
    @abstractmethod
    def retrieve(self, query_text: str, top_k: int, threshold: float = 0.0) -> list[tuple]: ...


class VectorOnlyRetriever(RetrievalStrategy):
    # 쿼리 임베딩 → cosine 유사도 검색 → threshold 미만 컷
    def retrieve(self, query_text: str, top_k: int, threshold: float = 0.0) -> list[tuple]:
        query_embedding = llm.embed([query_text])[0]
        chunks = db.search_chunks(query_embedding, top_k=top_k)
        return [(content, score) for content, score in chunks if score >= threshold]


class BM25OnlyRetriever(RetrievalStrategy):
    # 풀텍스트 매칭 (ts_rank). score 단위가 cosine과 다름 (0~∞)
    def retrieve(self, query_text: str, top_k: int, threshold: float = 0.0) -> list[tuple]:
        chunks = db.search_chunks_bm25(query_text, top_k=top_k)
        return [(content, score) for content, score in chunks if score >= threshold]


class HybridRetriever(RetrievalStrategy):
    # Vector + BM25 결과를 RRF(Reciprocal Rank Fusion)로 결합
    # threshold는 무시 (RRF score는 단위가 또 다름 — 필터링은 augment에서)
    def __init__(
        self,
        vector: VectorOnlyRetriever,
        bm25: BM25OnlyRetriever,
        rrf_k: int = 60,
    ):
        self.vector = vector
        self.bm25 = bm25
        self.rrf_k = rrf_k

    def retrieve(self, query_text: str, top_k: int, threshold: float = 0.0) -> list[tuple]:
        # 각 strategy에서 top_k*2 가져와서 RRF 결합 후 top_k로 컷
        # threshold는 의도적으로 무시 (각 구성요소 점수 단위 다름)
        pool = max(top_k * 2, 10)
        vector_results = self.vector.retrieve(query_text, top_k=pool, threshold=0.0)
        bm25_results = self.bm25.retrieve(query_text, top_k=pool, threshold=0.0)

        # RRF: score = Σ 1 / (rrf_k + rank)
        rrf: dict[str, float] = {}
        for rank, (content, _) in enumerate(vector_results):
            rrf[content] = rrf.get(content, 0.0) + 1 / (self.rrf_k + rank + 1)
        for rank, (content, _) in enumerate(bm25_results):
            rrf[content] = rrf.get(content, 0.0) + 1 / (self.rrf_k + rank + 1)

        sorted_results = sorted(rrf.items(), key=lambda x: x[1], reverse=True)
        return sorted_results[:top_k]
