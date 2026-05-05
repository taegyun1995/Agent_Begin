"""FastAPI 부트스트랩.

lifespan에서 ES 인덱스 초기화 후 인제스트/쿼리 라우터 등록.
비즈니스 로직 없음 — 도메인 라우터에 위임만.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.es import init_indices
from app.domains.ingest.router import router as ingest_router
from app.domains.query.router import router as query_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_indices()    # ES 인덱스 (chunks + documents)
    yield


app = FastAPI(title="RAG Agent", lifespan=lifespan)

app.include_router(ingest_router)
app.include_router(query_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", reload=True, host="0.0.0.0", port=8000)
