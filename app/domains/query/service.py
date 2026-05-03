from app.domains.query.graph import graph


class QueryService:
    def query(self, text: str) -> dict:
        # LangGraph 실행 — 그래프가 retriever → generator 흐름 관리
        result = graph.invoke({"query": text})
        return {
            "answer": result["answer"],
            "sources": result["sources"],
        }
