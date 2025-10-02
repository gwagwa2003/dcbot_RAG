from __future__ import annotations

from typing import List

from ..paths import UserContext
from ..vectorstore.chroma_store import ChromaVectorStore
from ..vectorstore.embeddings import EmbeddingService
from .llm import GeminiClient, RankedChunk


class RAGPipeline:
    """Coordinates retrieval and generation for answering questions."""

    def __init__(
        self,
        llm: GeminiClient,
        vector_store: ChromaVectorStore,
        embedder: EmbeddingService,
        top_k: int = 4,
    ) -> None:
        self.llm = llm
        self.vector_store = vector_store
        self.embedder = embedder
        self.top_k = top_k

    def ask(self, ctx: UserContext, question: str) -> str:
        query_embedding = self.embedder.embed_text(question)
        matches = self.vector_store.query(ctx, query_embedding, top_k=self.top_k)
        if not matches:
            return "I couldn't find any supporting context from your files. Try uploading new documents first."

        chunks: List[RankedChunk] = []
        for match in matches:
            metadata = match.get("metadata", {}) or {}
            metadata.setdefault("chunk_id", match.get("id"))
            chunks.append(RankedChunk(text=match.get("text", ""), metadata=metadata))
        return self.llm.generate_answer(question, chunks)
