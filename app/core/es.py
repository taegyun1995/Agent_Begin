from elasticsearch import Elasticsearch

from app.config import settings

CHUNKS_INDEX = "chunks"
DOCUMENTS_INDEX = "documents"

# 모듈 레벨 싱글톤 — Elasticsearch 클라이언트는 lazy connection이라 import 시점에 안 끊김
client = Elasticsearch(settings.es_url)


CHUNKS_MAPPING = {
    "mappings": {
        "properties": {
            "document_id": {"type": "keyword"},
            "chunk_index": {"type": "integer"},
            "content": {
                "type": "text",
                "analyzer": "nori",   # 한국어 형태소 분석 (조사 처리)
            },
            "embedding": {
                "type": "dense_vector",
                "dims": 1024,         # bge-m3
                "index": True,
                "similarity": "cosine",
            },
            "embed_model": {"type": "keyword"},
            "source_type": {"type": "keyword"},  # 검색 필터용 denormalize
            "created_at": {"type": "date"},
        }
    }
}

DOCUMENTS_MAPPING = {
    "mappings": {
        "properties": {
            "source_type": {"type": "keyword"},
            "file_path": {"type": "keyword"},
            "raw_text": {"type": "text", "analyzer": "nori"},
            "created_at": {"type": "date"},
        }
    }
}


def init_indices() -> None:
    # 앱 시작 시 호출 — 인덱스가 없으면 매핑 적용해 생성
    if not client.indices.exists(index=CHUNKS_INDEX):
        client.indices.create(index=CHUNKS_INDEX, body=CHUNKS_MAPPING)
    if not client.indices.exists(index=DOCUMENTS_INDEX):
        client.indices.create(index=DOCUMENTS_INDEX, body=DOCUMENTS_MAPPING)
