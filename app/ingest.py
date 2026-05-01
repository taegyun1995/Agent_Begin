import re

from app import db, llm

# 청킹 설정 (Phase 1 하드코딩)
CHUNK_SIZE = 500
OVERLAP = 50


def _preprocess(text: str) -> str:
    # 연속 공백 제거, 빈 줄 정리, 앞뒤 공백 제거
    text = text.strip()
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {2,}', ' ', text)
    return text


def _chunk(text: str) -> list[str]:
    # OverlapChunker: chunk_size 간격으로 자르되 overlap만큼 겹치게
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start += CHUNK_SIZE - OVERLAP
    return chunks


def ingest(text: str) -> dict:
    text = _preprocess(text)
    chunks = _chunk(text)

    # 청크 하나씩 임베딩 (Phase 1 — 배치 없이 단순하게)
    embeddings = llm.embed(chunks)

    db.save_chunks(chunks, embeddings)

    return {"chunk_count": len(chunks)}
