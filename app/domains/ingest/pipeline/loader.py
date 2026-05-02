from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LoadedDocument:
    # 인제스트 파이프라인이 청킹/Selector에 넘길 정규화된 입력
    text: str
    source_type: str           # "plain" | "text_file"
    file_ext: str | None = None
    file_path: str | None = None  # 원본 저장 경로 (file 입력 시)


class Loader(ABC):
    # 입력(텍스트/파일)을 LoadedDocument로 변환
    @abstractmethod
    def load(self, source) -> LoadedDocument: ...


class PlainLoader(Loader):
    def load(self, source: str) -> LoadedDocument:
        return LoadedDocument(text=source, source_type="plain")
