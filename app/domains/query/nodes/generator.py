from app.core import llm


def build_prompt(query: str, chunks: list[tuple]) -> str:
    # 검색된 청크를 컨텍스트로 조합해서 프롬프트 구성
    context = "\n\n".join([f"[문서 {i + 1}]\n{content}" for i, (content, _) in enumerate(chunks)])
    return f"""주어진 컨텍스트를 바탕으로 질문에 답변하세요.
컨텍스트가 없으면 관련 문서를 찾을 수 없다고 답변하세요.

컨텍스트:
{context}

질문: {query}"""


def generate(prompt: str) -> str:
    return llm.generate(prompt)
