from __future__ import annotations

from pathlib import Path
from typing import Iterable

from .chunker import Chunker
from .models import IngestedDocument, TextChunk
from .parsers import parse_file


class IngestionService:
    """High-level ingestion orchestrator combining parsing and chunking."""

    def __init__(self, chunker: Chunker | None = None) -> None:
        self.chunker = chunker or Chunker()

    def process(self, path: Path, extra_metadata: dict[str, str] | None = None) -> tuple[IngestedDocument, list[TextChunk]]:
        document = parse_file(path)
        base_metadata = {
            "document_id": document.document_id,
            "source_name": document.source_name,
            **document.metadata,
            **(extra_metadata or {}),
        }
        chunks = self.chunker.build_chunks(document.text, base_metadata, document.document_id)
        return document, chunks

    def iter_chunks(self, path: Path, extra_metadata: dict[str, str] | None = None) -> Iterable[TextChunk]:
        _, chunks = self.process(path, extra_metadata)
        return chunks
