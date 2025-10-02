from __future__ import annotations

from typing import Iterable, List

import tiktoken

from .models import TextChunk

_DEFAULT_CHUNK_TOKENS = 800
_DEFAULT_OVERLAP_TOKENS = 200
_FALLBACK_CHARS = 3500
_FALLBACK_OVERLAP = 600


class Chunker:
    """Split text into overlapping chunks aware of token counts when available."""

    def __init__(
        self,
        chunk_tokens: int = _DEFAULT_CHUNK_TOKENS,
        overlap_tokens: int = _DEFAULT_OVERLAP_TOKENS,
    ) -> None:
        if overlap_tokens >= chunk_tokens:
            raise ValueError("overlap_tokens must be smaller than chunk_tokens")
        self.chunk_tokens = chunk_tokens
        self.overlap_tokens = overlap_tokens
        self._encoding = self._load_encoding()

    def build_chunks(self, text: str, base_metadata: dict[str, str], prefix: str) -> List[TextChunk]:
        if not text or text.isspace():
            return []

        if self._encoding:
            return list(self._token_chunks(text, base_metadata, prefix))
        return list(self._character_chunks(text, base_metadata, prefix))

    def _token_chunks(self, text: str, base_metadata: dict[str, str], prefix: str) -> Iterable[TextChunk]:
        tokens = self._encoding.encode(text)
        step = self.chunk_tokens - self.overlap_tokens
        for index in range(0, len(tokens), step):
            segment_tokens = tokens[index : index + self.chunk_tokens]
            if not segment_tokens:
                continue
            chunk_text = self._encoding.decode(segment_tokens)
            chunk_id = f"{prefix}_{index // step:04d}"
            yield TextChunk(
                chunk_id=chunk_id,
                text=chunk_text.strip(),
                metadata={**base_metadata, "offset_tokens": index, "chunk_id": chunk_id},
            )

    def _character_chunks(self, text: str, base_metadata: dict[str, str], prefix: str) -> Iterable[TextChunk]:
        step = _FALLBACK_CHARS - _FALLBACK_OVERLAP
        for index in range(0, len(text), step):
            segment = text[index : index + _FALLBACK_CHARS]
            chunk_id = f"{prefix}_{index // step:04d}"
            yield TextChunk(
                chunk_id=chunk_id,
                text=segment.strip(),
                metadata={**base_metadata, "offset_chars": index, "chunk_id": chunk_id},
            )

    @staticmethod
    def _load_encoding():
        try:
            return tiktoken.get_encoding("cl100k_base")
        except Exception:
            return None
