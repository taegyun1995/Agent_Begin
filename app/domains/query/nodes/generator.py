"""generator 노드 — RAG의 'G' (Generation) 책임.

순수 LLM 호출만. 프롬프트 조립(=A)은 augment 노드의 책임이라 분리.
"""
from app.core import llm


def generate(prompt: str) -> str:
    # 순수 LLM 호출 (RAG의 G). 프롬프트 조립(=A)은 augment 노드 책임.
    return llm.generate(prompt)
