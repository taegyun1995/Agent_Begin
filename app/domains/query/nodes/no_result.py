"""no_result 노드 — retrieve/fallback 둘 다 빈 결과일 때 종단.

LLM 호출 없이 고정 응답 — 토큰/시간 절약. fallback도 통과 못 한 쿼리는 답변할 컨텍스트가
없으므로 LLM에 던져봐야 hallucination 위험만.
"""
NO_RESULT_MESSAGE = "관련 문서를 찾을 수 없습니다."


def no_result_node(state: dict) -> dict:
    # retrieve + fallback 둘 다 빈 결과 → LLM 호출 없이 고정 응답
    return {
        "answer": NO_RESULT_MESSAGE,
        "sources": [],
    }
