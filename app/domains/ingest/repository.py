from app.core import db


class DocumentRepository:
    def save(self, source_type: str, file_path: str | None, raw_text: str | None) -> int:
        # documents INSERT 후 새로 생성된 id 반환 (chunks와 1:N 연결용)
        conn = db.get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO documents (source_type, file_path, raw_text)
                    VALUES (%s, %s, %s)
                    RETURNING id
                    """,
                    (source_type, file_path, raw_text),
                )
                doc_id = cur.fetchone()[0]
            conn.commit()
            return doc_id
        finally:
            conn.close()


class ChunkRepository:
    def save(
        self,
        document_id: int,
        chunks: list[str],
        embeddings: list[list[float]],
        embed_model: str,
    ) -> None:
        # chunks INSERT — document_id에 묶이고 chunk_index로 순서 보존
        conn = db.get_connection()
        try:
            with conn.cursor() as cur:
                for idx, (content, embedding) in enumerate(zip(chunks, embeddings)):
                    cur.execute(
                        """
                        INSERT INTO chunks
                            (document_id, chunk_index, content, embedding, embed_model)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (document_id, idx, content, embedding, embed_model),
                    )
            conn.commit()
        finally:
            conn.close()
