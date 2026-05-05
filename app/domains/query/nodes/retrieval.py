"""검색 전략 — Vector / BM25 / Hybrid.

RetrievalStrategy ABC + 3개 구현체. 모두 ES 인덱스를 검색.

- VectorOnlyRetriever: knn_search (dense_vector + cosine). 의미 유사도 강함
- BM25OnlyRetriever:   match query (nori 분석기). 정확 단어 매칭 강함
- HybridRetriever:     Vector + BM25 → 코드 측 RRF(k=60)로 결합. 둘의 장점 결합

threshold 의미는 전략마다 다름 (vector: cosine, bm25: BM25 raw, hybrid: 무시).
"""
from abc import ABC, abstractmethod

from app.core import es, llm


class RetrievalStrategy(ABC):
    # 쿼리 → 관련 청크 list 반환
    # threshold 의미는 전략마다 다름 (vector: cosine, bm25: BM25 raw, hybrid: 무시)
    @abstractmethod
    def retrieve(self, query_text: str, top_k: int, threshold: float = 0.0) -> list[tuple]: ...


class VectorOnlyRetriever(RetrievalStrategy):
    # ES knn_search (dense_vector + cosine)
    # ES dense_vector cosine score = (1 + cosine) / 2 → 우리는 cosine으로 환산해 threshold 의미 유지
    def retrieve(self, query_text: str, top_k: int, threshold: float = 0.0) -> list[tuple]:
        query_embedding = llm.embed([query_text])[0]
        response = es.client.search(
            index=es.CHUNKS_INDEX,
            knn={
                "field": "embedding",
                "query_vector": query_embedding,
                "k": top_k,
                "num_candidates": max(top_k * 4, 50),
            },
            size=top_k,
        )
        results = []
        for hit in response["hits"]["hits"]:
            cosine = 2 * hit["_score"] - 1
            if cosine >= threshold:
                results.append((hit["_source"]["content"], cosine))
        return results


class BM25OnlyRetriever(RetrievalStrategy):
    # ES match query (BM25 + nori 분석기)
    # BM25 score는 0~∞ 단위 — threshold가 vector와 의미 다름
    def retrieve(self, query_text: str, top_k: int, threshold: float = 0.0) -> list[tuple]:
        response = es.client.search(
            index=es.CHUNKS_INDEX,
            query={"match": {"content": query_text}},
            size=top_k,
        )
        return [
            (hit["_source"]["content"], hit["_score"])
            for hit in response["hits"]["hits"]
            if hit["_score"] >= threshold
        ]


class HybridRetriever(RetrievalStrategy):
    # Vector + BM25 결과를 RRF로 결합 (코드 측 RRF)
    # threshold는 무시 (RRF score 단위 또 다름)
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
        pool = max(top_k * 2, 10)
        vector_results = self.vector.retrieve(query_text, top_k=pool, threshold=0.0)
        bm25_results = self.bm25.retrieve(query_text, top_k=pool, threshold=0.0)

        rrf: dict[str, float] = {}
        for rank, (content, _) in enumerate(vector_results):
            rrf[content] = rrf.get(content, 0.0) + 1 / (self.rrf_k + rank + 1)
        for rank, (content, _) in enumerate(bm25_results):
            rrf[content] = rrf.get(content, 0.0) + 1 / (self.rrf_k + rank + 1)

        return sorted(rrf.items(), key=lambda x: x[1], reverse=True)[:top_k]
