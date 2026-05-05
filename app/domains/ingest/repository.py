"""ES 영속 계층.

- DocumentRepository: 원본/메타를 `documents` 인덱스에 저장 (1건씩 index)
- ChunkRepository: 청크들을 `chunks` 인덱스에 bulk 색인 (document_id로 1:N 묶음)

ID는 클라이언트 생성 UUID. refresh=True로 인제스트 직후 검색 가능 (학습 단계 편의).
"""
import uuid
from datetime import datetime, timezone

from app.core import es


class DocumentRepository:
    def save(self, source_type: str, file_path: str | None, raw_text: str | None) -> str:
        # ES documents 인덱스에 색인. 클라이언트 생성 UUID를 doc id로.
        doc_id = str(uuid.uuid4())
        es.client.index(
            index=es.DOCUMENTS_INDEX,
            id=doc_id,
            document={
                "source_type": source_type,
                "file_path": file_path,
                "raw_text": raw_text,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            refresh=True,  # 학습 단계 — 즉시 검색 가능하도록
        )
        return doc_id


class ChunkRepository:
    def save(
        self,
        document_id: str,
        chunks: list[str],
        embeddings: list[list[float]],
        embed_model: str,
        source_type: str,
    ) -> None:
        # ES chunks 인덱스에 bulk 색인. source_type은 검색 필터용 denormalize.
        # refresh=True — 인제스트 직후 검색에서 보이도록 (학습 단계 편의)
        if not chunks:
            return
        now = datetime.now(timezone.utc).isoformat()
        actions = []
        for idx, (content, embedding) in enumerate(zip(chunks, embeddings)):
            actions.append({"index": {"_index": es.CHUNKS_INDEX}})
            actions.append({
                "document_id": document_id,
                "chunk_index": idx,
                "content": content,
                "embedding": embedding,
                "embed_model": embed_model,
                "source_type": source_type,
                "created_at": now,
            })
        es.client.bulk(operations=actions, refresh=True)
