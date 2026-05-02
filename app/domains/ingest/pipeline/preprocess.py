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
