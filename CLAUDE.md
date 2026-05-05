## 프로젝트 개요

로컬 LLM 기반 **RAG 서버**. 문서를 임베딩해서 Elasticsearch에 색인하고, 쿼리 시 관련 청크를 검색해 LLM으로 답변 생성.

**현재 단계**: 단일 RAG 파이프라인 (자율 의사결정/도구 호출 없음). LangGraph는 분기/state 표현 도구로만 사용.
**진화 방향**: 도메인(어린이 식단 → 헬스케어) 진입하며 agent 단계로 확장 예정 (Tool calling + ReAct).

스택/실행 방법은 [README.md](README.md) 참고.

## 도메인 구조 한 줄 요약

- `app/core/` — 도메인 공용 (`es.py` ES 클라이언트, `llm.py` Ollama 클라이언트)
- `app/domains/ingest/` — 인제스트 (loader/preprocess/chunk Strategy + IngestService Facade)
- `app/domains/query/` — 쿼리 (LangGraph StateGraph + retriever/augment/generator/no_result 노드)
- `chainlit_app.py` — Chat UI (별도 프로세스, RAG 서버 비즈니스 로직과 무관. HTTP 호출만)

## 코드 패턴

코드 작성 시 다음 패턴을 따른다:

- **Strategy ABC** — `ChunkStrategy`, `PreprocessStrategy`, `RetrievalStrategy`, `RerankStrategy` 모두 ABC + 구현체. **호출자는 추상 타입에만 의존**, 구체 구현체 직접 사용 금지
- **Selector** — 구현체 N개 중 입력 보고 자동 선택해야 할 때 (`ChunkStrategySelector`). 구현체 1개뿐일 땐 도입하지 않음 (YAGNI)
- **Facade** — `IngestService`/`QueryService`가 도메인 진입점. router는 service만 호출, service 내부 구조 모름
- **StateGraph** — 쿼리 흐름은 LangGraph가 관리. 분기 추가 시 if/else가 아닌 conditional edge로

## 추가 시 주의

- **새 Strategy 구현체 추가 시**: ABC 시그니처 그대로 따르기, 호출자 코드 무수정 보장
- **graph.py 노드 추가 시**: state TypedDict에 새 필드 추가 + 노드 함수는 dict 반환 (LangGraph가 자동 머지)
- **ES 매핑 변경 시**: `app/core/es.py:CHUNKS_MAPPING` / `DOCUMENTS_MAPPING` 수정 + `init_indices()`는 idempotent (재배포 시 기존 인덱스에 영향 X — 매핑 변경은 reindex 필요)

## 문서

- README: 실행 방법, API, 환경변수 — [README.md](README.md)
- 아키텍처: [docs/architecture.md](docs/architecture.md)
- 인덱스 스키마: [docs/schema.md](docs/schema.md)
- 개발 계획/단계: [PLAN.md](PLAN.md) (git 미포함)

@docs/conventions.md
