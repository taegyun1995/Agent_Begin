from app.core import db, llm


def retrieve(query_text: str, top_k: int, threshold: float = 0.0) -> list[tuple]:
    # 쿼리 임베딩 → pgvector 유사도 검색 → threshold 미만 컷
    query_embedding = llm.embed([query_text])[0]
    chunks = db.search_chunks(query_embedding, top_k=top_k)
    return [(content, score) for content, score in chunks if score >= threshold]
