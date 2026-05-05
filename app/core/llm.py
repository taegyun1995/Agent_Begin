"""Ollama 클라이언트 래퍼.

외부 LLM 의존성을 한 곳에 격리 — 백엔드 교체 시 여기만 수정.
- `embed()`: bge-m3 임베딩 (1024차원)
- `generate()`: llama3.2 텍스트 생성
"""
import ollama

from app.config import settings


def embed(texts: list[str]) -> list[list[float]]:
    # 텍스트 리스트를 벡터 리스트로 변환
    # bge-m3 기준 각 텍스트 → 1024차원 float 배열
    response = ollama.embed(model=settings.embed_model, input=texts)
    return response.embeddings  # [[0.1, 0.2, ...], ...]


def generate(prompt: str) -> str:
    # 프롬프트를 LLM에 보내고 텍스트 응답 반환
    response = ollama.chat(
        model=settings.llm_model,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": settings.llm_temperature}
    )
    return response.message.content
