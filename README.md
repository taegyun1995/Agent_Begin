# RAG Agent

로컬 LLM 기반 **RAG (Retrieval-Augmented Generation) 서버**. 문서를 임베딩해서 pgvector에 저장하고, 쿼리 시 관련 청크를 검색해 LLM이 답변을 생성한다. 외부 API에 의존하지 않는 self-hosted 구성.

> 현재는 단일 파이프라인 RAG 서버. 향후 도메인 특화(어린이 식단/헬스케어) + Tool calling 기반 agent로 확장 계획.

## 스택

- **FastAPI** + **uvicorn** — API 서버
- **Ollama** — 로컬 LLM (`bge-m3` 임베딩 1024차원 / `llama3.2` 생성)
- **PostgreSQL + pgvector** — 벡터 DB (Docker)
- **LangGraph** — 쿼리 파이프라인 흐름 제어 (분기 / fallback / no_result)

## 시작하기

### 1. 사전 준비

```bash
# Ollama 설치 + 모델 다운로드
brew install ollama
ollama pull bge-m3
ollama pull llama3.2
```

### 2. 가상환경 + 의존성

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. 환경변수

```bash
cp .env.example .env
```

`.env.example`이 로컬 Docker 기본값으로 채워져 있어 바로 동작. 필요 시 `RETRIEVAL_STRATEGY` 등 조정.

### 4. 실행 (터미널 3개)

```bash
docker-compose up -d              # 터미널 1: DB
ollama serve                      # 터미널 2: LLM
uvicorn app.main:app --reload     # 터미널 3: 앱
```

Swagger UI: <http://localhost:8000/docs>

## API

| 메서드 | 경로 | 설명 |
|---|---|---|
| POST | `/ingest` | 텍스트 인제스트 (전처리 → 청킹 → 임베딩 → 저장) |
| POST | `/ingest/file` | 파일 업로드 인제스트 (인코딩 자동 감지 + 원본 저장) |
| POST | `/query` | 유사 문서 검색 + LLM 답변 생성 |

### 예시

**텍스트 인제스트**
```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"text": "FastAPI는 Python 기반 모던 웹 프레임워크."}'
# → {"document_id": 1, "chunk_count": 1}
```

**파일 인제스트**
```bash
curl -X POST http://localhost:8000/ingest/file \
  -F "file=@README.md"
# → {"document_id": 2, "chunk_count": 5}
# uploads/<sha256>.md 에 원본 저장됨
```

**쿼리**
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "FastAPI 특징 알려줘"}'
# → {"answer": "...", "sources": ["청크1...", "청크2...", "청크3..."]}
```

## 환경변수

`.env.example` 참고. 주요 옵션:

| 키 | 의미 | 기본값 |
|---|---|---|
| `EMBED_MODEL` | 임베딩 모델 | `bge-m3` |
| `LLM_MODEL` | 생성 LLM | `llama3.2` |
| `LLM_TEMPERATURE` | 생성 온도 | `0.1` |
| `TOP_K` | retrieve 최대 청크 수 | `5` |
| `RETRIEVAL_STRATEGY` | 검색 전략: `vector` / `bm25` / `hybrid` | `vector` |
| `RETRIEVAL_THRESHOLD` | 1차 retrieve 통과 점수 (vector cosine 기준) | `0.7` |
| `FALLBACK_THRESHOLD` | 1차 결과 없을 때 fallback 통과 점수 | `0.5` |
| `UPLOADS_DIR` | 파일 업로드 저장 경로 | `./uploads` |
| `DB_URL` | PostgreSQL 연결 URL | (필수) |
| `OLLAMA_URL` | Ollama 서버 URL | `http://localhost:11434` |

## 프로젝트 구조

```
app/
├── core/                # 도메인 공용 (db, llm 클라이언트)
├── main.py              # FastAPI 부트스트랩
└── domains/
    ├── ingest/          # 인제스트 도메인
    │   ├── pipeline/    # loader / preprocess / chunk (Strategy 패턴)
    │   ├── repository.py
    │   ├── router.py
    │   ├── schemas.py
    │   └── service.py
    └── query/           # 쿼리 도메인
        ├── nodes/       # retriever / augment / generator / no_result
        ├── graph.py     # LangGraph StateGraph
        ├── router.py
        ├── schemas.py
        └── service.py
```

## 파이프라인 흐름

### 인제스트

```
POST /ingest 또는 /ingest/file
  ↓
IngestService:
  Loader (PlainLoader 또는 FileLoader)
    ↓ LoadedDocument(text, source_type, file_ext, file_path)
  WhitespacePreprocessor
    ↓ 공백/빈 줄 정리된 text
  ChunkStrategySelector (입력 보고 자동 선택)
    ↓ FixedChunker | OverlapChunker | ParagraphChunker
  chunker.chunk(text)
    ↓ list[chunk]
  llm.embed(chunks)              ← Ollama 호출. 실패 시 DB 안 만짐 (orphan 방지)
    ↓ list[vector]
  DocumentRepository.save        → document_id
  ChunkRepository.save           → chunks 1:N으로 묶임
    ↓
{document_id, chunk_count}
```

### 쿼리

```
POST /query
  ↓
LangGraph StateGraph:
  retriever (top-k=5, th=0.7)
    ↓ 결과 있음? ─Yes─→ augment (rerank top-3 + build_prompt) → generator → END
                  ─No──→ fallback retrieve (th=0.5)
                          ↓ 결과 있음? ─Yes─→ augment → generator → END
                                       ─No──→ no_result (LLM 호출 X) → END
```

## 개발 참고

- 아키텍처/진화 다이어그램: [docs/architecture.md](docs/architecture.md)
- DB 스키마: [docs/schema.md](docs/schema.md)
- 개발 계획: PLAN.md (git 미포함)
