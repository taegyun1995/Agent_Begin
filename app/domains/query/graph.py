"""쿼리 LangGraph StateGraph 정의.

흐름:
  retriever → (score ≥ 0.7?) ─Yes─→ augment → generator → END
                              ─No──→ fallback retrieve(0.5) → (있음?) ─Yes─→ augment → ...
                                                                       ─No──→ no_result → END

State는 단일 TypedDict — 노드 간 자동 머지.
새 노드 추가 = `add_node` + `add_edge` (또는 `add_conditional_edges`).
"""
from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.config import settings
from app.domains.query.nodes import augment, generator, no_result, retriever


class QueryState(TypedDict, total=False):
    # 그래프가 노드 사이에서 전달하는 상태
    query: str
    chunks: list[tuple]      # retriever 또는 fallback 결과
    reranked: list[tuple]    # augment 후 (top-3)
    prompt: str
    answer: str
    sources: list[str]


def retriever_node(state: QueryState) -> dict:
    chunks = retriever.retrieve(
        state["query"],
        top_k=settings.top_k,
        threshold=settings.retrieval_threshold,
    )
    return {"chunks": chunks}


def fallback_retriever_node(state: QueryState) -> dict:
    # threshold 낮춰서 재시도
    chunks = retriever.retrieve(
        state["query"],
        top_k=settings.top_k,
        threshold=settings.fallback_threshold,
    )
    return {"chunks": chunks}


def generator_node(state: QueryState) -> dict:
    answer = generator.generate(state["prompt"])
    sources = [content for content, _ in state.get("reranked", [])]
    return {"answer": answer, "sources": sources}


def _has_results(state: QueryState) -> str:
    # 1차 retrieve 후: chunks 비었으면 fallback, 있으면 augment
    return "augment" if state.get("chunks") else "fallback"


def _has_fallback_results(state: QueryState) -> str:
    # fallback 후: chunks 비었으면 no_result(LLM 호출 X), 있으면 augment
    return "augment" if state.get("chunks") else "no_result"


def _build_graph():
    # retriever(th=0.7) → 있음? ─Yes─→ augment → generator → END
    #                          ─No──→ fallback(th=0.5) → 있음? ─Yes─→ augment → generator → END
    #                                                          ─No──→ no_result → END
    g = StateGraph(QueryState)
    g.add_node("retriever", retriever_node)
    g.add_node("fallback", fallback_retriever_node)
    g.add_node("augment", augment.augment_node)
    g.add_node("generator", generator_node)
    g.add_node("no_result", no_result.no_result_node)

    g.set_entry_point("retriever")
    g.add_conditional_edges("retriever", _has_results, {"augment": "augment", "fallback": "fallback"})
    g.add_conditional_edges("fallback", _has_fallback_results, {"augment": "augment", "no_result": "no_result"})
    g.add_edge("augment", "generator")
    g.add_edge("generator", END)
    g.add_edge("no_result", END)

    return g.compile()


graph = _build_graph()
