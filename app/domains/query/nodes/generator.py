from app.core import llm


def generate(prompt: str) -> str:
    # 프롬프트 조립(=A)은 Phase 3에서 augment 노드로 분리됨
    # 여기는 순수 LLM 호출만 (=G)
    return llm.generate(prompt)
