from app.core import db


class ChunkRepository:
    def save(self, chunks: list[str], embeddings: list[list[float]]) -> None:
        conn = db.get_connection()
        try:
            with conn.cursor() as cur:
                for content, embedding in zip(chunks, embeddings):
                    cur.execute(
                        "INSERT INTO chunks (content, embedding) VALUES (%s, %s)",
                        (content, embedding)
                    )
            conn.commit()
        finally:
            conn.close()
