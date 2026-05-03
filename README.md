# RAG Agent

로컬 LLM 기반 RAG (Retrieval-Augmented Generation) 에이전트.

## 스택

- **FastAPI** + **uvicorn** — API 서버
- **Ollama** — 로컬 LLM (bge-m3 임베딩, llama3.2 생성)
- **PostgreSQL + pgvector** — 벡터 DB (Docker)

## 시작하기

### 1. 사전 준비

```bash
# Ollama 설치
brew install ollama

# 모델 다운로드
ollama pull llama3.2
ollama pull bge-m3
```

### 2. 가상환경 세팅

Python 프로젝트는 가상환경(`.venv`)으로 패키지를 격리해서 관리한다.
터미널 새로 열 때마다 활성화 필요. PyCharm에서 인터프리터를 `.venv`로 설정하면 자동 활성화.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. 환경변수 설정

```bash
cp .env.example .env
# .env 파일 열어서 값 확인
```

### 4. 실행

```bash
# DB 실행 (Docker Desktop 먼저 켜기)
docker-compose up -d

# Ollama 서버 실행 (별도 터미널)
ollama serve

# 앱 실행
python -m app.main
```

## API

| 메서드 | 경로 | 설명 |
|---|---|---|
| POST | `/ingest` | 텍스트 인제스트 (전처리 → 청킹 → 임베딩 → 저장) |
| POST | `/ingest/file` | 파일 업로드 인제스트 (인코딩 자동 감지 + 원본 저장) |
| POST | `/query` | 유사 문서 검색 후 LLM 요약 |

Swagger UI: `http://localhost:8000/docs`

## 개발 참고

- 아키텍처: [docs/architecture.md](docs/architecture.md)
- DB 스키마: [docs/schema.md](docs/schema.md)
- 개발 계획: PLAN.md (git 미포함)
