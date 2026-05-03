import psycopg2
from pgvector.psycopg2 import register_vector  # psycopg2에 vector 타입 등록해주는 어댑터

from app.config import settings


def get_connection():
    # DB 연결 생성 + pgvector 타입 등록
    conn = psycopg2.connect(settings.db_url)
    register_vector(conn)
    return conn


def init_db():
    # 앱 시작 시 한 번 실행 — 테이블이 없으면 생성
    conn = psycopg2.connect(settings.db_url)  # register_vector 전에 extension 먼저 생성
    try:
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector")  # pgvector 확장 활성화
        conn.commit()
    finally:
        conn.close()

    conn = get_connection()  # extension 생성 후 vector 타입 등록
    try:
        with conn.cursor() as cur:
            # documents: 원본 문서
            # plain: raw_text 채움 / text_file: file_path 채움
            cur.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id          SERIAL PRIMARY KEY,
                    source_type VARCHAR NOT NULL,
                    file_path   TEXT,
                    raw_text    TEXT,
                    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # chunks: documents에 1:N으로 묶임
            # embed_model로 모델 불일치 감지 (모델 바뀌면 재임베딩 필요)
            # tsv: BM25 풀텍스트 검색용 (Phase 5에서 추가)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS chunks (
                    id          SERIAL PRIMARY KEY,
                    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                    chunk_index INT NOT NULL,
                    content     TEXT NOT NULL,
                    embedding   vector(1024) NOT NULL,
                    embed_model VARCHAR NOT NULL,
                    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # tsvector 컬럼: GENERATED — content가 바뀌면 자동 갱신
            # 'simple' config: 한국어 토크나이저 미내장이라 whitespace 기반 (영문/한글 모두 OK)
            cur.execute("""
                ALTER TABLE chunks
                ADD COLUMN IF NOT EXISTS tsv tsvector
                    GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED
            """)
            # GIN 인덱스: tsvector 검색 가속
            cur.execute("""
                CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING GIN (tsv)
            """)
        conn.commit()
    finally:
        conn.close()


def search_chunks(query_embedding: list[float], top_k: int) -> list[tuple]:
    # 쿼리 벡터와 가장 유사한 청크를 cosine 거리 기준으로 검색
    # <=> 연산자 = pgvector cosine 거리 (낮을수록 유사)
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT content, 1 - (embedding <=> %s::vector) AS score
                FROM chunks
                ORDER BY score DESC
                LIMIT %s
                """,
                (query_embedding, top_k)
            )
            return cur.fetchall()  # [(content, score), ...]
    finally:
        conn.close()


def search_chunks_bm25(query_text: str, top_k: int) -> list[tuple]:
    # 풀텍스트 매칭 기반 검색 (TF-IDF 변형, BM25 근사)
    # ts_rank score는 0~∞ 범위 — vector cosine과 단위 다름 (RRF로 결합)
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT content, ts_rank(tsv, plainto_tsquery('simple', %s)) AS score
                FROM chunks
                WHERE tsv @@ plainto_tsquery('simple', %s)
                ORDER BY score DESC
                LIMIT %s
                """,
                (query_text, query_text, top_k),
            )
            return cur.fetchall()
    finally:
        conn.close()
