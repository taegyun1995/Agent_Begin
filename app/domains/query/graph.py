from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.config import settings
from app.domains.query.nodes import augment, generator, retriever


class QueryState(TypedDict, total=False):
    # 그래프가 노드 사이에서 전달하는 상태. total=False라 노드가 채워가는 필드들.
    query: str
    chunks: list[tuple]      # retriever 결과 (top-k=5)
    reranked: list[tuple]    # augment 후 (top-3)
    prompt: str              # augment에서 만든 컨텍스트 프롬프트
    answer: str              # generator 결과
    sources: list[str]


def retriever_node(state: QueryState) -> dict:
    chunks = retriever.retrieve(state["query"], top_k=settings.top_k)
    return {"chunks": chunks}


def generator_node(state: QueryState) -> dict:
    # G — 프롬프트 받아서 LLM 호출만
    answer = generator.generate(state["prompt"])
    sources = [content for content, _ in state["reranked"]]
    return {"answer": answer, "sources": sources}


def _build_graph():
    # Phase 3 commit 2: retriever → augment → generator (분기 아직 없음)
    g = StateGraph(QueryState)
    g.add_node("retriever", retriever_node)
    g.add_node("augment", augment.augment_node)
    g.add_node("generator", generator_node)
    g.set_entry_point("retriever")
    g.add_edge("retriever", "augment")
    g.add_edge("augment", "generator")
    g.add_edge("generator", END)
    return g.compile()


graph = _build_graph()
