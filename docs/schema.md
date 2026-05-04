# DB 스키마

## documents (원본 문서)
```sql
CREATE TABLE documents (
  id          UUID PRIMARY KEY,  -- SHA256 해시 기반 (중복 감지)
  source_type VARCHAR NOT NULL,  -- "plain" or "text_file"
  file_path   TEXT,              -- text_file: uploads/xxx.txt / plain: NULL
  raw_text    TEXT,              -- plain: 원본 텍스트 / text_file: NULL
  created_at  TIMESTAMP NOT NULL DEFAULT NOW()
);
```

## chunks (청크)
```sql
CREATE TABLE chunks (
  id           UUID PRIMARY KEY,
  document_id  UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  chunk_index  INT NOT NULL,           -- 문서 내 순서 (앞뒤 문맥 확장에 활용)
  content      TEXT NOT NULL,          -- 청크 텍스트 (overlap 포함)
  embedding    vector(1024) NOT NULL,  -- bge-m3 기준 1024차원
  embed_model  VARCHAR NOT NULL,       -- 모델 불일치 감지용
  created_at   TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
```

## query_logs (쿼리 이력)

> 관측성 도입 시점에 추가 예정. PLAN의 "향후 검토" 섹션 참고.

```sql
CREATE TABLE query_logs (
  id                  UUID PRIMARY KEY,
  query_text          TEXT NOT NULL,
  retrieved_chunk_ids UUID[],        -- retrieve 결과 (top-k=5)
  reranked_chunk_ids  UUID[],        -- augment 후 실제 사용 (상위 3개)
  llm_model           VARCHAR NOT NULL,
  answer              TEXT,          -- 실패 시 NULL
  has_result          BOOLEAN NOT NULL,
  created_at          TIMESTAMP NOT NULL DEFAULT NOW()
);
```
