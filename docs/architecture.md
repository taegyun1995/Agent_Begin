# 아키텍처

현재 시점의 최종 아키텍처. 진화 이력은 git log + PLAN.md 참조.

---

## 인제스트 파이프라인

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    C([Client])

    subgraph PIPE["IngestService 파이프라인"]
        direction LR
        IS[IngestService]
        LD[Loader<br/>plain / file]
        PR[PreprocessStrategy<br/>Whitespace]
        CK[ChunkStrategySelector<br/>Fixed / Overlap / Paragraph]
        EM[임베딩]
        DSV[DocumentRepo<br/>save]
        CSV[ChunkRepo<br/>bulk index]
        IS --> LD --> PR --> CK --> EM --> DSV --> CSV
    end

    subgraph INFRA["Infrastructure"]
        direction TB
        OL[Ollama<br/>bge-m3]
        ESD[(ES documents<br/>원본/메타)]
        ESC[(ES chunks<br/>content + vector)]
    end

    C --> A1[POST /ingest]
    C --> A2[POST /ingest/file]
    A1 --> IS
    A2 --> IS

    EM -.embed.-> OL
    DSV -.index.-> ESD
    CSV -.bulk.-> ESC
```

| 단계 | 내용 |
|---|---|
| Loader | `PlainLoader` (text 직접) / `FileLoader` (charset-normalizer로 인코딩 감지 + uploads/ 저장) |
| 전처리 | `PreprocessStrategy` ABC + `WhitespacePreprocessor` (공백/빈 줄 정리) |
| 청킹 | `ChunkStrategy` ABC + `Fixed/Overlap/Paragraph` + `ChunkStrategySelector` (입력 보고 자동 선택) |
| 임베딩 | `bge-m3` (Ollama). 청크 리스트를 한 번의 호출로 처리. **DB 색인 전 호출 — 실패 시 orphan 방지** |
| 저장 (documents) | `DocumentRepository` → ES `documents` 인덱스 (UUID 자동 생성, refresh=true) |
| 저장 (chunks) | `ChunkRepository` → ES `chunks` 인덱스 (bulk, refresh=true) |
| IngestService | Facade — 위 단계를 한 메서드로 묶음 |

**응답**: `{ document_id (UUID), chunk_count }`

---

## 쿼리 파이프라인 (LangGraph)

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    User([User])

    subgraph UI["Chainlit UI (별도 프로세스, 선택)"]
        CL[chainlit_app.py]
    end

    Client([API Client<br/>curl / Swagger 등])

    subgraph QSV["QueryService"]
        QS[QueryService]
        subgraph LG["LangGraph StateGraph"]
            direction LR
            RT[retriever<br/>RetrievalStrategy]
            D1{score ≥ 0.7?}
            FB[fallback retriever<br/>th=0.5]
            D2{score ≥ 0.5?}
            AU[augment<br/>Rerank + build_prompt]
            GE[generator]
            NR[no_result]

            RT --> D1
            D1 -->|Yes| AU
            D1 -->|No| FB --> D2
            D2 -->|Yes| AU
            D2 -->|No| NR
            AU --> GE
        end
        QS --> RT
    end

    subgraph INFRA["Infrastructure"]
        direction TB
        OL[Ollama<br/>bge-m3 + llama3.2]
        ES[(ES chunks)]
    end

    User --> CL
    CL -.HTTP POST /query.-> A3[POST /query]
    Client --> A3
    A3 --> QS

    RT -.embed query.-> OL
    RT -.knn / match / RRF.-> ES
    FB -.knn / match / RRF.-> ES
    GE -.generate.-> OL
```

| 단계 | 내용 |
|---|---|
| retrieve | bge-m3 임베딩 → ES 검색 (전략에 따라 knn / match / 둘 다) |
| 분기 D1 | `score ≥ retrieval_threshold` (vector cosine 기준, default 0.7) — 결과 없으면 fallback |
| fallback retrieve | `score ≥ fallback_threshold` (default 0.5)로 재시도 |
| 분기 D2 | fallback 결과 없으면 `no_result` (LLM 호출 X) |
| augment | `RerankStrategy` ABC + `ScoreReranker` (top-5 → top-3) → `build_prompt` (RAG의 A) |
| generate | `llama3.2` (Ollama) 호출 |
| no_result | "관련 문서를 찾을 수 없습니다" 고정 응답 |
| QueryService | LangGraph StateGraph invoke |

**응답**: `{ answer, sources: [str] }`

## RetrievalStrategy

`.env`의 `RETRIEVAL_STRATEGY`로 선택:

| 전략 | 구현 | ES 호출 |
|---|---|---|
| `vector` | `VectorOnlyRetriever` | `knn_search` (dense_vector + cosine) |
| `bm25` | `BM25OnlyRetriever` | `match` query (nori 분석기) |
| `hybrid` | `HybridRetriever` | knn + match 각각 호출 → 코드 측 RRF 결합 (k=60) |

vector cosine score는 ES의 `(1 + cos) / 2` 형태에서 cosine 값으로 환산되어 threshold에 일관 사용.

## Infrastructure

- **Ollama** (로컬 LLM 서버) — `bge-m3` 임베딩 + `llama3.2` 생성
- **Elasticsearch 8.x + Kibana** (Docker) — `chunks` / `documents` 두 인덱스. `analysis-nori` 플러그인 (한국어 형태소)

DB 스키마는 [schema.md](schema.md) 참고.

---

## 향후 확장: Agent Server와의 통합

이 RAG 서버는 **검색 인프라**로 자기 역할에 고정. 자율 의사결정/도구 호출이 필요한 도메인 솔루션은 **별도 Agent Server**로 분리해서 이 RAG를 도구 1개로 사용.

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    Client([Client])

    subgraph AGENT["Agent Server (별도 프로젝트)"]
        direction TB
        AS[LangGraph<br/>ReAct + Plan-Execute]
        subgraph TOOLS["Tools"]
            direction TB
            T1[rag_search]
            T2[nutrition_calc]
            T3[allergy_check]
            T4[meal_calendar]
        end
        SAFE[답변 안전성 검증]
        AUDIT[(Audit Log<br/>compliance)]
        USER[(User / Profile<br/>부모-자녀)]
        AS --> TOOLS
        AS --> SAFE
        AS -.audit.-> AUDIT
        AS -.read.-> USER
    end

    subgraph RAG["RAG Server (이 프로젝트, 그대로)"]
        direction TB
        API[POST /ingest, /query]
        ES_DB[(Elasticsearch)]
        API --> ES_DB
    end

    subgraph EXT["외부 도메인 서비스"]
        direction TB
        NUT[(영양 DB<br/>식약처 등)]
        ALG[(알레르기 정보)]
        CAL[캘린더 API]
    end

    Client --> AS
    T1 -.HTTP POST /query.-> API
    T2 -.HTTP / lib.-> NUT
    T3 -.HTTP / lib.-> ALG
    T4 -.HTTP.-> CAL
```

### 분리 원칙

| 책임 | RAG Server (이 프로젝트) | Agent Server (별도 프로젝트) |
|---|---|---|
| 도메인 의존성 | **무관** (어떤 텍스트든 인제스트/검색) | **특화** (어린이 식단/헬스케어) |
| Stateless? | ✅ | ❌ (대화 history) |
| 응답 시간 | 수초 | 수십 초 (ReAct 루프) |
| LLM 호출/요청 | 1회 | N회 (도구 호출 + 평가 루프) |
| 컴플라이언스 layer | 일반 | **Audit / 안전성 검증 강제** |

### 통신 방식

- **HTTP REST** — agent의 `rag_search` 도구가 이 RAG 서버의 `POST /query` 호출
- 코드 변화 0 — RAG 서버는 일반 HTTP API, agent는 일반 HTTP client (`httpx` 등)
- 격상 시나리오:
  - 응답 streaming UI 필요 → SSE 추가
  - 매우 높은 throughput → gRPC 검토
  - 인제스트가 비동기 (Slack/Discord webhook 등) → Message Queue (Redis Streams → 관리형 Kafka)

### 인프라 토폴로지 (예시)

```yaml
# docker-compose (개발) 또는 K8s (프로덕션) 내부
networks:
  internal:

services:
  rag-server:        # 이 프로젝트
  elasticsearch:
  kibana:
  ollama:            # 로컬

  agent-server:      # 별도 프로젝트
  # ... agent용 PostgreSQL (user/audit), Redis (대화 state) 등
```

Agent는 `http://rag-server:8000/query`로 내부 통신 (외부 노출 X).
