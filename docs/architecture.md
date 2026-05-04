# 아키텍처

> 전체 목표 아키텍처 기준. 각 항목에 구현 Phase 표시.

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    C([Client])

    subgraph INGEST["인제스트 파이프라인"]
        direction LR
        A1[POST /ingest]
        A2[POST /ingest/file]
        DS[IngestService]
        LD[Load]
        PR[전처리]
        CK[청킹]
        EM[임베딩]
        SV[저장]
    end

    subgraph QUERY["쿼리 파이프라인"]
        direction LR
        A3[POST /query]
        QS[QueryService]
        RT[retrieve]
        D1{결과?}
        FB[fallback]
        D2{결과?}
        AU[augment]
        GE[generate]
        NR[no_result]
    end

    subgraph INFRA["Infrastructure"]
        direction TB
        OL[Ollama]
        PG[pgvector]
    end

    C --> A1
    C --> A2
    C --> A3

    A1 --> DS
    A2 --> DS
    DS --> LD --> PR --> CK --> EM --> SV

    A3 --> QS
    QS --> RT --> D1
    D1 -->|있음| AU
    D1 -->|없음| FB --> D2
    D2 -->|있음| AU
    D2 -->|없음| NR
    AU --> GE

    EM --> OL
    SV --> PG
    RT --> OL
    RT --> PG
    GE --> OL
    GE --> PG
```

---

## 인제스트 파이프라인

| 단계 | 내용 | Phase |
|---|---|---|
| Load | plain: text 직접 / text_file: 인코딩 감지 + uploads 저장 | Phase 1 (plain) / Phase 2 (file) |
| 전처리 | 공백 정리, strip | Phase 1 (인라인) / Phase 2 (PreprocessStrategy ABC) |
| 청킹 | OverlapChunker, chunk_size=500, overlap=50 | Phase 1 (하드코딩) / Phase 2 (ChunkStrategy ABC) |
| 임베딩 | bge-m3, 청크 하나씩 | Phase 1 / Phase 4 (배치 + 재시도 + 캐시) |
| 저장 | chunks 테이블 insert | Phase 1 / Phase 4 (documents 분리 + 트랜잭션) |
| IngestService | Facade 패턴으로 파이프라인 묶기 | Phase 2 |

**Phase 1/2 응답**: `{ chunk_count }`
**Phase 4+ 응답**: `{ document_id, chunk_count, embed_model, source_type }`

---

## 쿼리 파이프라인

| 단계 | 내용 | Phase |
|---|---|---|
| retrieve | bge-m3 임베딩 → pgvector 검색 top-k=5, threshold=0.7 | Phase 1 |
| fallback retrieve | threshold=0.5 재시도 | Phase 3 |
| augment | Phase 1/2: generator 안에 `build_prompt` 인라인 / Phase 3: 별도 노드 + ScoreReranker → 상위 3개 선택 | Phase 1 (인라인) / Phase 3 (노드 분리 + 리랭킹) |
| generate | Ollama LLM, temperature=0.1, llm_model 동적 변경 | Phase 1 |
| query_logs | 쿼리 이력 저장 (성공/실패 무관) | (보류 — PLAN의 향후 검토) |
| QueryService | Facade로 retrieve → generate 함수 합성 | Phase 2 |
| LangGraph 도입 | StateGraph로 분기/fallback 표현 (분기 생기는 시점) | Phase 3 |
| RetrievalStrategy | VectorOnly / BM25Only / Hybrid (RRF) | Phase 5 |

**Phase 1/2 응답**: `{ answer, sources }`
**Phase 3+ 응답**: `{ answer, sources: [{chunk_index, content}], llm_model }`

---

## Phase별 진화

각 Phase는 **하나의 축**만 중점적으로 진화시킨다. 한 번에 여러 축을 건드리지 않는 게 마이그레이션 비용을 낮춘다.

### Phase 1 — MVP, 직선 함수 호출

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    C([Client])
    A1[POST /ingest]
    A3[POST /query]

    subgraph APP["app/ (플랫)"]
        direction TB
        subgraph IG["ingest()"]
            direction LR
            PR1[전처리<br/>인라인]
            CK1[OverlapChunker<br/>하드코딩]
            EM1[임베딩<br/>단건]
            SV1[INSERT]
            PR1 --> CK1 --> EM1 --> SV1
        end
        subgraph QR["query()"]
            direction LR
            QE1[쿼리 임베딩]
            SR1[유사도 검색]
            GE1[generate]
            QE1 --> SR1 --> GE1
        end
    end

    subgraph INFRA
        OL[Ollama<br/>bge-m3 + llama3.2]
        PG[(chunks<br/>단일 테이블)]
    end

    C --> A1 --> IG
    C --> A3 --> QR
    EM1 -.-> OL
    SV1 -.-> PG
    QE1 -.-> OL
    SR1 -.-> PG
    GE1 -.-> OL
```

**특징**
- 모듈: `app/` 플랫 (`ingest.py`, `query.py`, `db.py`, `llm.py`)
- 분기 없음, 에러 처리 최소
- DB: `chunks` 한 테이블, `embedding vector(1024)`만
- 응답: `{ chunk_count }`, `{ answer, sources }`

---

### Phase 2 — 도메인 분리 + Strategy 패턴

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    C([Client])
    A1[POST /ingest]
    A2[POST /ingest/file]
    A3[POST /query]

    subgraph DOC["domains/ingest"]
        direction TB
        DS[IngestService<br/>Facade]
        LD[Loader<br/>plain / file]
        subgraph PRES["PreprocessStrategy ABC"]
            WP[Whitespace]
        end
        subgraph CKS["ChunkStrategy ABC"]
            FX[Fixed]
            OV[Overlap]
            PA[Paragraph]
        end
        EM2[임베딩]
        SV2[저장]
        DS --> LD --> PRES --> CKS --> EM2 --> SV2
    end

    subgraph QRY["domains/query"]
        direction LR
        QS[QueryService<br/>Facade]
        subgraph QN["nodes/"]
            direction LR
            RT2[retriever]
            AU2[build_prompt<br/>인라인 = A]
            GE2[generator]
            RT2 --> AU2 --> GE2
        end
        QS --> RT2
    end

    C --> A1 --> DS
    C --> A2 --> DS
    C --> A3 --> QS
```

**Phase 1 → 2 변화점**
- **구조**: 플랫 → `domains/ingest`, `domains/query`로 도메인 분리
- **확장점**: 청킹/전처리에 ABC 도입 → 새 전략 추가 시 기존 코드 수정 없음
- **입력 채널**: `/ingest/file` 추가 (charset-normalizer로 인코딩 감지)
- **쿼리 도메인 분리**: `nodes/retriever`, `nodes/generator` 분할 — `build_prompt`(=RAG의 A)는 generator 안에 인라인 유지 (Phase 3에서 별도 augment 노드로 추출 예정)
- **흐름 제어는 그대로**: 분기/루프 없음 → LangGraph는 아직 도입 X, Facade는 함수 합성으로

---

### Phase 3 — 쿼리 분기 (LangGraph 등장)

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    C([Client]) --> A3[POST /query] --> QS[QueryService]

    subgraph QRY["domains/query"]
        direction TB
        subgraph LG["LangGraph StateGraph"]
            direction LR
            RT[retriever<br/>top-k=5, th=0.7]
            D1{score ≥ 0.7<br/>결과 있음?}
            FB[fallback retriever<br/>th=0.5]
            D2{score ≥ 0.5<br/>결과 있음?}
            subgraph AUG["augment 노드"]
                direction LR
                subgraph RSABC["RerankStrategy ABC"]
                    SR[ScoreReranker<br/>top-5 → top-3]
                end
                BP[build_prompt<br/>← Phase 2 generator에서 이동]
                SR --> BP
            end
            GE[generator<br/>LLM 호출]
            NR[no_result<br/>문서 없음 응답]
            RT --> D1
            D1 -->|Yes| AUG
            D1 -->|No| FB --> D2
            D2 -->|Yes| AUG
            D2 -->|No| NR
            AUG --> GE
        end
        QS --> LG
    end

    PG[(pgvector<br/>chunks)]
    RT -.-> PG
    FB -.-> PG
```

**Phase 2 → 3 변화점**
- **분기 등장** → LangGraph가 비로소 값을 함: `score ≥ threshold` 비교 + `fallback`(0.7 → 0.5) 루프
- **augment 노드 분리**: Phase 2의 `generator` 안 `build_prompt`가 augment로 이동
- **리랭킹**: `RerankStrategy ABC` + `ScoreReranker` (top-5 → top-3, 관련도 압축)
- **no_result 분기**: 빈 결과일 때 "문서 없음" 응답

---

### Phase 4 — 인제스트 안정성

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    C([Client]) --> AI[POST /ingest, /ingest/file] --> IS[IngestService]

    subgraph INGEST["domains/ingest (강화)"]
        direction LR
        IS --> LD[Loader] --> PR[전처리] --> CK[청킹]
        CK --> CACHE[임베딩 캐시<br/>SHA256 키]
        CACHE --> EBE[배치 임베딩<br/>+ exponential backoff 재시도]
        EBE --> TX
        subgraph TX["트랜잭션 (전체 성공/롤백)"]
            direction LR
            DSV[documents INSERT]
            CSV[chunks INSERT<br/>FK: document_id]
            DSV --> CSV
        end
    end

    subgraph DB["pgvector (Alembic 관리)"]
        direction TB
        DOC[(documents)]
        CHK[(chunks)]
        DOC ==1:N==> CHK
    end

    TX -.-> DB
```

**Phase 3 → 4 변화점**
- **DB 모델 분리**: `chunks` 단독 → `documents` ↔ `chunks` (1:N FK)
- **트랜잭션**: `documents`/`chunks` INSERT를 단일 트랜잭션으로 — 부분 실패 시 전체 롤백
- **배치 임베딩**: 청크 하나씩 → `batch_size`개 묶어서 호출 (Ollama 호출 횟수 ↓)
- **재시도**: exponential backoff (Ollama 일시 장애 대응)
- **임베딩 캐시**: 동일 텍스트 SHA256 키로 재임베딩 방지
- **Alembic 도입**: `init_db` DDL → 버전 관리되는 마이그레이션

---

### Phase 5 — 하이브리드 검색 (pgvector 내부)

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    QS[QueryService] --> LG[LangGraph]
    LG --> RT[retriever]

    subgraph RSABC["RetrievalStrategy ABC"]
        direction TB
        VO[VectorOnly<br/>cosine, HNSW]
        BM[BM25Only<br/>tsvector + ts_rank]
        HY[Hybrid<br/>RRF / weighted]
    end

    RT --> RSABC

    subgraph PG["pgvector (인프라 그대로)"]
        direction TB
        VEC[vector index<br/>HNSW]
        TS[tsvector + GIN]
    end

    RSABC -.-> PG
```

**Phase 4 → 5 변화점**
- **인프라 그대로**: pgvector 유지, 인덱스만 추가 (`tsvector` + GIN)
- **`RetrievalStrategy` ABC**: `VectorOnly` / `BM25Only` / `Hybrid` 3개 구현체
- **결합 방식**: RRF(Reciprocal Rank Fusion) 또는 weighted score fusion
- **측정**: 동일 쿼리셋으로 retrieval 품질 정량 비교 — 다음 Phase 진입 판단 근거

---

### Phase 6 — OpenSearch 마이그레이션 (조건부)

⚠️ Phase 5 측정에서 pgvector 한계가 명확할 때만 진행. 그렇지 않으면 스킵.

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    QS[QueryService] --> LG[LangGraph] --> RT[retriever]
    RT --> RSABC[RetrievalStrategy ABC]

    RSABC --> OSI[OpenSearchHybridRetriever]
    OSI --> OS[(OpenSearch)]

    subgraph LEGACY["pgvector"]
        PG[(chunks/documents)]
    end
```

**Phase 5 → 6 변화점**
- **인프라 추가**: OpenSearch + dashboards 컨테이너
- **`RetrievalStrategy` 인터페이스 유지** → LangGraph/QueryService 코드 무수정 (Strategy 효과 회수)
- **데이터 동기화**: pgvector → OpenSearch 마이그레이션 스크립트 또는 dual-write
- **점진 전환**: feature flag로 backend 토글 (롤백 가능성 확보)

---

### 한눈에: Phase별 진화축

| 축 | P1 | P2 | P3 | P4 | P5 | P6 |
|---|---|---|---|---|---|---|
| **구조** | 플랫 `app/` | 도메인 분리 | (유지) | (유지) | (유지) | (유지) |
| **확장점** | 하드코딩 | Strategy ABC | + Rerank ABC | (유지) | + Retrieval ABC | (유지) |
| **흐름 제어** | 직선 함수 | 직선 + Facade | LangGraph 분기/루프 | (유지) | (유지) | (유지) |
| **augmentation (RAG의 A)** | generator 인라인 | (유지) | 별도 노드 + Rerank | (유지) | (유지) | (유지) |
| **DB** | chunks | (유지) | (유지) | + documents (1:N) | + tsvector 인덱스 | OpenSearch 백엔드 |
| **검색** | cosine | (유지) | + fallback threshold | (유지) | + BM25 하이브리드 (RRF) | (백엔드 교체) |
| **임베딩** | 단건 | (유지) | (유지) | 배치 + 재시도 + 캐시 | (유지) | (유지) |
| **입력 채널** | plain | + file | (유지) | (유지) | (유지) | (유지) |
| **DB 마이그레이션** | init_db | (유지) | (유지) | + Alembic | (유지) | (유지) |
