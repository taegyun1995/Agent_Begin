"""retriever 노드 — RetrievalStrategy의 thin wrapper.

`settings.retrieval_strategy` 값에 따라 모듈 로딩 시 단일 전략 선택.
graph.py는 retriever.retrieve()만 호출 — 어느 전략인지 모름.
"""
from app.config import settings
from app.domains.query.nodes import retrieval


def _build_strategy() -> retrieval.RetrievalStrategy:
    # settings.retrieval_strategy에 따라 전략 선택. 모듈 로딩 시 한 번 실행.
    name = settings.retrieval_strategy.lower()
    vector = retrieval.VectorOnlyRetriever()
    bm25 = retrieval.BM25OnlyRetriever()
    if name == "vector":
        return vector
    if name == "bm25":
        return bm25
    if name == "hybrid":
        return retrieval.HybridRetriever(vector=vector, bm25=bm25)
    raise ValueError(f"unknown retrieval_strategy: {name!r} (vector | bm25 | hybrid)")


_strategy = _build_strategy()


def retrieve(query_text: str, top_k: int, threshold: float = 0.0) -> list[tuple]:
    # graph.py와의 호환을 위한 thin wrapper. 실제 검색은 _strategy가 수행.
    return _strategy.retrieve(query_text, top_k, threshold)
