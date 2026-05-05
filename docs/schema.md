# 인덱스 스키마

Elasticsearch 8.x 기준. `analysis-nori` 플러그인 사용 (한국어 형태소).
정의 코드: [`app/core/es.py`](../app/core/es.py).

## chunks (검색 대상)

검색 단위. `content` + 1024차원 임베딩 + 메타.

```json
{
  "mappings": {
    "properties": {
      "document_id":  { "type": "keyword" },
      "chunk_index":  { "type": "integer" },
      "content":      { "type": "text", "analyzer": "nori" },
      "embedding":    {
        "type": "dense_vector",
        "dims": 1024,
        "index": true,
        "similarity": "cosine"
      },
      "embed_model":  { "type": "keyword" },
      "source_type":  { "type": "keyword" },
      "created_at":   { "type": "date" }
    }
  }
}
```

- `content` — 청크 텍스트. nori 토크나이저로 한국어 조사 분리 (BM25 정확도 ↑)
- `embedding` — bge-m3 결과(1024차원). cosine 유사도 + knn_search 인덱스
- `source_type` — `documents`에서 denormalize. 검색 필터용 (`plain` / `text_file`)
- `embed_model` — 모델 불일치 감지용 (모델 변경 시 재임베딩 필요한지 판단)

## documents (원본 메타)

원본 텍스트 + 메타. 검색은 안 함 (fetch 전용).

```json
{
  "mappings": {
    "properties": {
      "source_type":  { "type": "keyword" },
      "file_path":    { "type": "keyword" },
      "raw_text":     { "type": "text", "analyzer": "nori" },
      "created_at":   { "type": "date" }
    }
  }
}
```

- `source_type` — `plain` (raw_text 채움) / `text_file` (file_path 채움)
- `file_path` — `text_file`인 경우 디스크 경로 (`uploads/<sha256>.<ext>`)
- `raw_text` — `plain`인 경우 원본 텍스트 (file은 디스크에 있어 NULL)

## ID 정책

- 둘 다 client 측 `uuid.uuid4()` 생성 → ES `_id`로 사용
- chunks의 `document_id` 필드로 documents의 `_id` 참조 (1:N)
- ES 자체 join 안 함 — 응용 측에서 필요 시 별도 `es.get(index="documents", id=...)` 호출
