from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.db import init_db
from app.core.es import init_indices
from app.domains.ingest.router import router as ingest_router
from app.domains.query.router import router as query_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()         # pgvector 테이블 (Commit 2에서 제거 예정)
    init_indices()    # ES 인덱스 (chunks + documents)
    yield


app = FastAPI(title="RAG Agent", lifespan=lifespan)

app.include_router(ingest_router)
app.include_router(query_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", reload=True, host="0.0.0.0", port=8000)
