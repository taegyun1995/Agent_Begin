from app.core import db, llm


def retrieve(query_text: str, top_k: int) -> list[tuple]:
    # 쿼리 임베딩 → pgvector 유사도 검색
    query_embedding = llm.embed([query_text])[0]
    return db.search_chunks(query_embedding, top_k=top_k)
