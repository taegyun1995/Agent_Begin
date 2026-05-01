## 프로젝트 개요

로컬 LLM 기반 RAG (Retrieval-Augmented Generation) 에이전트.
문서를 임베딩해서 벡터 DB에 저장하고, 쿼리 시 관련 청크를 검색해 LLM으로 요약/답변을 생성한다.

## 스택

- **LLM**: Ollama (로컬)
- **임베딩 모델**: bge-m3
- **Vector DB**: PostgreSQL + pgvector (Docker)
- **에이전트 프레임워크**: LangGraph
- **API**: FastAPI

## 문서

- 아키텍처 및 파이프라인: [docs/architecture.md](docs/architecture.md)
- DB 스키마: [docs/schema.md](docs/schema.md)
- 개발 계획: [PLAN.md](PLAN.md)

## 개발 단계

- **Phase 1**: MVP — 플랫한 구조로 동작하는 것 먼저
- **Phase 2**: 도메인 분리 + Strategy 패턴 도입
- **Phase 3**: LangGraph 고도화 + 안정성 추가
- **Phase 4**: OpenSearch 마이그레이션 (하이브리드 검색 비교)

@docs/conventions.md
