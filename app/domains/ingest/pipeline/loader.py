"""입력 → 정규화된 LoadedDocument 변환.

다양한 입력 형식(텍스트/파일/...)을 동일한 자료구조로 통일해 다음 단계로 넘김.
새 입력 채널 추가 = Loader 구현체 1개 추가.

- PlainLoader: text 문자열 → 그대로 통과 (source_type=plain)
- FileLoader:  UploadFile → 인코딩 자동 감지 + 디코딩 + 원본은 sha256 해시 파일명으로 저장
"""
import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from charset_normalizer import from_bytes
from fastapi import UploadFile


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


class FileLoader(Loader):
    # 텍스트 파일 업로드 → 인코딩 감지 → 원본은 sha256 기반 파일명으로 저장
    def __init__(self, uploads_dir: str):
        self.uploads_dir = Path(uploads_dir)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)

    def load(self, source: UploadFile) -> LoadedDocument:
        content = source.file.read()

        # 인코딩 감지 (utf-8, cp949, euc-kr 등 자동 판별)
        match = from_bytes(content).best()
        text = str(match) if match else content.decode("utf-8", errors="replace")

        # 원본 파일을 sha256.<ext>로 저장 (중복 자동 dedup)
        ext = Path(source.filename or "").suffix
        save_path = self.uploads_dir / f"{hashlib.sha256(content).hexdigest()}{ext}"
        save_path.write_bytes(content)

        return LoadedDocument(
            text=text,
            source_type="text_file",
            file_ext=ext or None,
            file_path=str(save_path),
        )
