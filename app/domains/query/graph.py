from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.config import settings
from app.domains.query.nodes import generator, retriever


class QueryState(TypedDict, total=False):
    # 그래프가 노드 사이에서 전달하는 상태. total=False라 노드가 채워가는 필드들.
    query: str
    chunks: list[tuple]   # [(content, score), ...]
    prompt: str
    answer: str
    sources: list[str]


def retriever_node(state: QueryState) -> dict:
    chunks = retriever.retrieve(state["query"], top_k=settings.top_k)
    return {"chunks": chunks}


def generator_node(state: QueryState) -> dict:
    prompt = generator.build_prompt(state["query"], state["chunks"])
    answer = generator.generate(prompt)
    sources = [content for content, _ in state["chunks"]]
    return {"prompt": prompt, "answer": answer, "sources": sources}


def _build_graph():
    # Phase 3 commit 1: 분기 없음. retriever → generator 직선
    g = StateGraph(QueryState)
    g.add_node("retriever", retriever_node)
    g.add_node("generator", generator_node)
    g.set_entry_point("retriever")
    g.add_edge("retriever", "generator")
    g.add_edge("generator", END)
    return g.compile()


graph = _build_graph()
