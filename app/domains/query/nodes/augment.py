from abc import ABC, abstractmethod


class RerankStrategy(ABC):
    # 검색된 청크를 재랭킹/필터링해서 상위 k개로 압축
    @abstractmethod
    def rerank(self, chunks: list[tuple]) -> list[tuple]: ...


class ScoreReranker(RerankStrategy):
    # 단순 score 내림차순 → top_k 자르기
    # (retriever가 이미 정렬해서 주지만 명시적으로 잘라내는 책임을 augment로 이관)
    def __init__(self, top_k: int = 3):
        self.top_k = top_k

    def rerank(self, chunks: list[tuple]) -> list[tuple]:
        return sorted(chunks, key=lambda c: c[1], reverse=True)[: self.top_k]


def build_prompt(query: str, chunks: list[tuple]) -> str:
    # 검색된 청크를 컨텍스트로 조합 — RAG의 "A" (Augmentation)
    # Phase 2까진 generator.py에 인라인이었음. Phase 3에서 augment 노드로 이동.
    context = "\n\n".join([f"[문서 {i + 1}]\n{content}" for i, (content, _) in enumerate(chunks)])
    return f"""주어진 컨텍스트를 바탕으로 질문에 답변하세요.
컨텍스트가 없으면 관련 문서를 찾을 수 없다고 답변하세요.

컨텍스트:
{context}

질문: {query}"""


# Phase 3: 모듈 레벨 싱글톤. 다른 RerankStrategy 필요해지면 graph 빌드 시 주입으로 변경.
_reranker: RerankStrategy = ScoreReranker(top_k=3)


def augment_node(state: dict) -> dict:
    # rerank → build_prompt
    reranked = _reranker.rerank(state["chunks"])
    prompt = build_prompt(state["query"], reranked)
    return {"reranked": reranked, "prompt": prompt}
