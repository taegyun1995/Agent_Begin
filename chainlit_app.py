"""Chainlit chat UI — RAG 서버를 HTTP로 호출하는 별도 프로세스.

별도 서버로 실행:
    chainlit run chainlit_app.py

전제: RAG 서버가 RAG_SERVER_URL(default http://localhost:8000)에 떠있어야 함.
미래에 agent server 분리되면 RAG_SERVER_URL을 agent URL로 바꾸면 그대로 작동.
"""
import os

import chainlit as cl
import httpx

RAG_SERVER_URL = os.getenv("RAG_SERVER_URL", "http://localhost:8000")


@cl.on_chat_start
async def on_start():
    await cl.Message(
        content=(
            f"**RAG 서버 연결됨** (`{RAG_SERVER_URL}`)\n\n"
            "질문을 입력하면 인제스트된 문서에서 관련 청크를 검색해 답변합니다.\n"
            "데이터가 없으면 `POST /ingest`로 미리 인제스트하세요."
        )
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    msg = cl.Message(content="검색 중...")
    await msg.send()

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{RAG_SERVER_URL}/query",
                json={"query": message.content},
            )
            response.raise_for_status()
            result = response.json()
    except httpx.HTTPError as e:
        msg.content = f"❌ RAG 서버 호출 실패: {e}"
        await msg.update()
        return

    msg.content = result["answer"]

    # 출처 청크들을 사이드바 element로 표시
    sources = result.get("sources", [])
    if sources:
        msg.elements = [
            cl.Text(name=f"출처 {i + 1}", content=src, display="side")
            for i, src in enumerate(sources)
        ]

    await msg.update()
