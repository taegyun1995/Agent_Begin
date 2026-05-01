# 아키텍처

> 전체 목표 아키텍처 기준. 각 항목에 구현 Phase 표시.

```mermaid
%%{init: {'theme': 'dark'}}%%
flowchart LR
    C([Client])

    subgraph INGEST["인제스트 파이프라인"]
        direction LR
        A1[POST /embed]
        A2[POST /embed/file]
        DS[DocumentService]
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
| DocumentService | Facade 패턴으로 파이프라인 묶기 | Phase 2 |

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
| QueryService | Facade 패턴으로 LangGraph 실행 | Phase 2 |

**Phase 1 응답**: `{ answer, sources }`
**Phase 3+ 응답**: `{ answer, sources: [{chunk_index, content}], llm_model }`
