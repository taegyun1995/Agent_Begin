from pydantic_settings import BaseSettings  # .env 파일을 Python 객체로 읽어주는 라이브러리


class Settings(BaseSettings):
    # .env 키와 이름이 같으면 자동으로 값을 읽어옴
    # 기본값 없음 → .env에 없으면 에러 발생
    embed_model: str
    llm_model: str
    llm_temperature: float
    top_k: int
    db_url: str
    ollama_url: str
    es_url: str = "http://localhost:9200"  # Elasticsearch
    uploads_dir: str = "./uploads"  # 업로드된 원본 파일 저장 경로
    retrieval_threshold: float = 0.7  # 1차 retrieve 통과 점수 (vector cosine 기준)
    fallback_threshold: float = 0.5   # 1차 결과 없을 때 fallback 통과 점수
    retrieval_strategy: str = "vector"  # vector | bm25 | hybrid

    class Config:
        env_file = ".env"  # 읽어올 .env 파일 경로


# 앱 전체에서 이 인스턴스를 import해서 사용
# ex) from app.config import settings
settings = Settings()
