from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

from app.db import init_db
from app.ingest import ingest
from app.query import query as query_handler


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # 앱 시작 시 테이블 생성
    yield


app = FastAPI(title="RAG Agent", lifespan=lifespan)


# 요청/응답 스키마
class EmbedRequest(BaseModel):
    text: str


class QueryRequest(BaseModel):
    query: str


@app.post("/embed")
def embed(request: EmbedRequest):
    return ingest(request.text)


@app.post("/query")
def query(request: QueryRequest):
    return query_handler(request.query)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", reload=True, host="0.0.0.0", port=8000)
