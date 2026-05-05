"""텍스트 → 청크 리스트 분할 + 입력 보고 자동 전략 선택.

ChunkStrategy ABC + 3개 구현체:
- FixedChunker:     고정 크기 단순 분할
- OverlapChunker:   슬라이딩 윈도우 (문맥 끊김 방지)
- ParagraphChunker: 빈 줄 단위 분할 (단락 의미 보존)

ChunkStrategySelector: 입력 특성(파일 확장자 / 길이 / 단락 구조) 보고 자동 선택.
호출자(IngestService)는 어느 전략이 골라졌는지 모름.
"""
from abc import ABC, abstractmethod


class ChunkStrategy(ABC):
    # 텍스트를 청크 리스트로 자르는 전략 (입출력 시그니처 동일)
    @abstractmethod
    def chunk(self, text: str) -> list[str]: ...


class FixedChunker(ChunkStrategy):
    # 고정 크기로 단순 분할 (overlap 없음)
    def __init__(self, size: int = 500):
        self.size = size

    def chunk(self, text: str) -> list[str]:
        return [text[i:i + self.size] for i in range(0, len(text), self.size)]


class OverlapChunker(ChunkStrategy):
    # 슬라이딩 윈도우 — 청크 경계에서 문맥 끊김 방지
    def __init__(self, size: int = 500, overlap: int = 50):
        self.size = size
        self.overlap = overlap

    def chunk(self, text: str) -> list[str]:
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + self.size, len(text))
            chunks.append(text[start:end])
            if end == len(text):
                break
            start += self.size - self.overlap
        return chunks


class ParagraphChunker(ChunkStrategy):
    # 빈 줄(\n\n) 단위로 분할 — 의미 단위가 단락에 맞춰진 문서용
    # 단락이 max_size를 넘으면 그 단락만 fixed로 추가 분할
    def __init__(self, max_size: int = 500):
        self.max_size = max_size

    def chunk(self, text: str) -> list[str]:
        paragraphs = [p for p in text.split('\n\n') if p.strip()]
        chunks = []
        for p in paragraphs:
            if len(p) <= self.max_size:
                chunks.append(p)
            else:
                for i in range(0, len(p), self.max_size):
                    chunks.append(p[i:i + self.max_size])
        return chunks


class ChunkStrategySelector:
    # 입력 특성에 따라 적절한 청크 전략을 자동 선택
    def __init__(
        self,
        fixed: FixedChunker,
        overlap: OverlapChunker,
        paragraph: ParagraphChunker,
    ):
        self.fixed = fixed
        self.overlap = overlap
        self.paragraph = paragraph

    def select(self, text: str, source_type: str, file_ext: str | None) -> ChunkStrategy:
        # 1. 마크다운 → 단락 구조가 의도된 포맷이므로 Paragraph
        if file_ext == ".md":
            return self.paragraph
        # 2. 짧은 텍스트 → overlap 의미 없음, Fixed로 충분
        if len(text) < 1000:
            return self.fixed
        # 3. 빈 줄이 많은 긴 텍스트 → 단락 구조로 간주
        if self._is_paragraph_structured(text):
            return self.paragraph
        # 4. 디폴트 → 안전하게 Overlap
        return self.overlap

    @staticmethod
    def _is_paragraph_structured(text: str) -> bool:
        # 빈 줄(\n\n)이 3개 이상이면 단락 구조로 판정
        return text.count('\n\n') >= 3
