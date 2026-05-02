from app.config import settings
from app.domains.query.nodes import generator, retriever


class QueryService:
    def query(self, text: str) -> dict:
        chunks = retriever.retrieve(text, top_k=settings.top_k)
        prompt = generator.build_prompt(text, chunks)
        answer = generator.generate(prompt)
        return {
            "answer": answer,
            "sources": [content for content, _ in chunks]
        }
