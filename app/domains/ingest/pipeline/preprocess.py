"""텍스트 노이즈 제거.

PreprocessStrategy ABC + 구현체. 출처(source_type) 무관하게 모든 텍스트에 동일 정책 적용.
새 정제 정책 추가 = Strategy 구현체 1개 추가.

- WhitespacePreprocessor: strip + 연속 공백/빈 줄 정리
"""
import re
from abc import ABC, abstractmethod


class PreprocessStrategy(ABC):
    # 텍스트 정규화/노이즈 제거 (입출력 시그니처 동일)
    @abstractmethod
    def process(self, text: str) -> str: ...


class WhitespacePreprocessor(PreprocessStrategy):
    # strip + 연속 공백/빈 줄 정리
    def process(self, text: str) -> str:
        text = text.strip()
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        return text
