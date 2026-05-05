"""QueryService — LangGraph 그래프 진입점.

라우터의 단순 입력(query 문자열)을 그래프 state로 변환해 invoke.
그래프가 분기/state 관리를 담당하므로 service 자체는 thin.
"""
from app.domains.query.graph import graph


class QueryService:
    def query(self, text: str) -> dict:
        # LangGraph 실행 — 그래프가 retriever → generator 흐름 관리
        result = graph.invoke({"query": text})
        return {
            "answer": result["answer"],
            "sources": result["sources"],
        }
