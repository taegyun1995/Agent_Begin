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
        LOG[(query_logs)]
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
    D2 -->|없음| GE
    AU --> GE --> LOG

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
| 임베딩 | bge-m3, 청크 하나씩 | Phase 1 / Phase 3 (배치 + 재시도) |
| 저장 | chunks 테이블 insert | Phase 1 / Phase 3 (documents 분리 + 트랜잭션) |
| IngestService | Facade 패턴으로 파이프라인 묶기 | Phase 2 |

**Phase 1 응답**: `{ document_id, chunk_count }`
**Phase 2+ 응답**: `{ document_id, chunk_count, embed_model, source_type }`

---

## 쿼리 파이프라인

| 단계 | 내용 | Phase |
|---|---|---|
| retrieve | bge-m3 임베딩 → pgvector 검색 top-k=5, threshold=0.7 | Phase 1 |
| fallback retrieve | threshold=0.5 재시도 | Phase 3 |
| augment | ScoreReranker → 상위 3개 선택, 컨텍스트 조합 | Phase 3 |
| generate | Ollama LLM, temperature=0.1, llm_model 동적 변경 | Phase 1 |
| query_logs | 쿼리 이력 저장 (성공/실패 무관) | Phase 3 |
| QueryService | Facade로 retrieve → generate 함수 합성 | Phase 2 |
| LangGraph 도입 | StateGraph로 분기/fallback 표현 (분기 생기는 시점) | Phase 3 |

**Phase 1 응답**: `{ answer, sources }`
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
    A2[POST /ingest/file<br/>★NEW]
    A3[POST /query]

    subgraph DOC["domains/ingest"]
        direction TB
        DS[IngestService<br/>Facade ★NEW]
        LD[Loader<br/>plain / file ★NEW]
        subgraph PRES["PreprocessStrategy ABC ★NEW"]
            WP[Whitespace]
        end
        subgraph CKS["ChunkStrategy ABC ★NEW"]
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
        QS[QueryService<br/>Facade ★NEW]
        RT2[retrieve]
        GE2[generate]
        QS --> RT2 --> GE2
    end

    C --> A1 --> DS
    C --> A2 --> DS
    C --> A3 --> QS
```

**Phase 1 → 2 변화점**
- **구조**: 플랫 → `domains/ingest`, `domains/query`로 도메인 분리
- **확장점**: 청킹/전처리에 ABC 도입 → 새 전략 추가 시 기존 코드 수정 없음
- **입력 채널**: `/ingest/file` 추가 (charset-normalizer로 인코딩 감지)
- **흐름 제어는 그대로**: 분기/루프 없음 → LangGraph는 아직 도입 X, Facade는 함수 합성으로

---

### Phase 3 — 분기/리랭킹/안정성 (LangGraph 등장)

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    C([Client]) --> A3[POST /query] --> QS[QueryService]

    subgraph LG["LangGraph StateGraph ★NEW"]
        direction LR
        RT[retrieve<br/>top-k=5, th=0.7]
        D1{결과?}
        FB[fallback retrieve<br/>th=0.5 ★NEW]
        D2{결과?}
        AU[augment<br/>ScoreReranker ★NEW]
        GE[generate]
        NR[no_result]

        RT --> D1
        D1 -->|있음| AU
        D1 -->|없음| FB --> D2
        D2 -->|있음| AU
        D2 -->|없음| NR
        AU --> GE
    end

    QS --> LG
    LG --> LOG[(query_logs ★NEW)]

    subgraph DB["pgvector"]
        DOC[(documents ★NEW)]
        CHK[(chunks)]
        DOC ===|1:N| CHK
    end

    subgraph ING["인제스트 강화"]
        direction TB
        EB[배치 임베딩 ★NEW]
        RTRY[재시도<br/>exponential backoff ★NEW]
        TX[트랜잭션<br/>전체 성공/롤백 ★NEW]
    end
```

**Phase 2 → 3 변화점**
- **분기 등장** → 비로소 LangGraph가 값을 함: `D1`, `D2` 분기 + `fallback` 루프
- **리랭킹**: `RerankStrategy ABC` + `ScoreRerankStrategy` (top-5 → top-3 컨텍스트 압축)
- **DB 분리**: `chunks` 단일 → `documents` ↔ `chunks` (1:N) + `query_logs` 관측성
- **인제스트 안정성**: 단건 → 배치, 실패 시 재시도, 부분 실패 방지(트랜잭션)
- **응답 확장**: `sources: [{chunk_index, content}]`, `llm_model` 포함

---

### Phase 4 — 검색 백엔드 교체 (하이브리드)

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    QS[QueryService] --> LG[LangGraph]
    LG --> RT[retrieve]

    subgraph SEARCH["검색 백엔드 교체 ★"]
        direction TB
        BM[BM25<br/>키워드 ★NEW]
        VEC[벡터 검색]
        FUSE[RRF / weighted fusion ★NEW]
        BM --> FUSE
        VEC --> FUSE
    end

    RT --> SEARCH
    SEARCH --> OS[(OpenSearch<br/>★pgvector 대체)]

    subgraph LEGACY["pgvector deprecated"]
        PG[(chunks/documents)]
    end
```

**Phase 3 → 4 변화점**
- **인프라 교체**: `pgvector` → `OpenSearch` (스키마 마이그레이션 포함)
- **검색 모델**: 단일 cosine → BM25 + 벡터 하이브리드 (RRF나 weighted score fusion)
- **retrieve 노드 인터페이스는 유지** → LangGraph 그래프 모양은 그대로, 안만 갈아끼움 (Strategy 패턴 효과)

---

### 한눈에: Phase별 진화축

| 축 | Phase 1 | Phase 2 | Phase 3 | Phase 4 |
|---|---|---|---|---|
| **구조** | 플랫 `app/` | 도메인 분리 | (유지) | (유지) |
| **확장점** | 하드코딩 | Strategy ABC | + Rerank ABC | (유지) |
| **흐름 제어** | 직선 함수 | 직선 + Facade | LangGraph 분기/루프 | (유지) |
| **DB** | chunks | (유지) | documents/query_logs 분리 | OpenSearch 교체 |
| **검색** | cosine | (유지) | + fallback threshold | + BM25 하이브리드 |
| **임베딩** | 단건 | (유지) | 배치 + 재시도 | (유지) |
| **입력 채널** | plain | + file | (유지) | (유지) |
| **관측성** | 없음 | 없음 | query_logs | (유지) |
