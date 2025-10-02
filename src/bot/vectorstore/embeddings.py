from __future__ import annotations

from functools import lru_cache
from typing import Iterable, List

from sentence_transformers import SentenceTransformer


@lru_cache(maxsize=1)
def _load_model(model_name: str) -> SentenceTransformer:
    return SentenceTransformer(model_name)


class EmbeddingService:
    """Thin wrapper around sentence-transformers for reuse."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self._model = _load_model(model_name)

    def embed_text(self, text: str) -> List[float]:
        return self._model.encode([text], convert_to_numpy=False)[0].tolist()

    def embed_documents(self, texts: Iterable[str]) -> List[List[float]]:
        return [vector.tolist() for vector in self._model.encode(list(texts), convert_to_numpy=True)]
