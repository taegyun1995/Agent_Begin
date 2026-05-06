"""앱 전역 설정.

`.env` 파일에서 자동 로드 (pydantic-settings).
모든 모듈은 `from app.config import settings`로 단일 인스턴스 공유.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # .env 키와 이름이 같으면 자동으로 값을 읽어옴
    # 기본값 없음 → .env에 없으면 에러 발생
    embed_model: str
    llm_model: str
    llm_temperature: float
    top_k: int
    ollama_url: str
    es_url: str = "http://localhost:9200"  # Elasticsearch
    uploads_dir: str = "./uploads"  # 업로드된 원본 파일 저장 경로
    retrieval_threshold: float = 0.7  # 1차 retrieve 통과 점수 (vector cosine 기준)
    fallback_threshold: float = 0.5   # 1차 결과 없을 때 fallback 통과 점수
    retrieval_strategy: str = "vector"  # vector | bm25 | hybrid

    class Config:
        env_file = ".env"  # 읽어올 .env 파일 경로
        extra = "ignore"   # Settings에 없는 키 (예: chainlit용 RAG_SERVER_URL) 무시


# 앱 전체에서 이 인스턴스를 import해서 사용
# ex) from app.config import settings
settings = Settings()
