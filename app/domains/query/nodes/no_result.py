NO_RESULT_MESSAGE = "관련 문서를 찾을 수 없습니다."


def no_result_node(state: dict) -> dict:
    # retrieve + fallback 둘 다 빈 결과 → LLM 호출 없이 고정 응답
    return {
        "answer": NO_RESULT_MESSAGE,
        "sources": [],
    }
