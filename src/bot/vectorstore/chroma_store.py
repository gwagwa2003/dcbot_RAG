from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Sequence

import chromadb
from chromadb.api import Collection

from ..paths import UserContext
from .registry import Registry


class ChromaVectorStore:
    """Wrapper around Chroma collections with per-user isolation."""

    def __init__(self, persist_path: Path, registry: Registry) -> None:
        self.persist_path = persist_path
        self.persist_path.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(self.persist_path))
        self.registry = registry

    def add_chunks(
        self,
        ctx: UserContext,
        chunks: Sequence,
        embeddings: Sequence[Sequence[float]],
    ) -> None:
        collection = self._collection_for(ctx)
        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        metadatas = [chunk.metadata for chunk in chunks]
        collection.add(ids=ids, documents=documents, metadatas=metadatas, embeddings=list(embeddings))

    def query(self, ctx: UserContext, query_embedding: Sequence[float], top_k: int = 4) -> List[dict]:
        collection = self._collection_for(ctx, create=False)
        if not collection:
            return []
        result = collection.query(query_embeddings=[list(query_embedding)], n_results=top_k)
        matches = []
        for ids, docs, metas in zip(result.get("ids", []), result.get("documents", []), result.get("metadatas", [])):
            for match_id, doc, meta in zip(ids or [], docs or [], metas or []):
                matches.append({
                    "id": match_id,
                    "text": doc,
                    "metadata": meta,
                })
        return matches

    def clear(self, ctx: UserContext) -> None:
        name = self.registry.get_collection(ctx)
        if name:
            self.client.delete_collection(name=name)
            self.registry.remove_collection(ctx)

    def _collection_for(self, ctx: UserContext, create: bool = True) -> Collection | None:
        name = self.registry.get_collection(ctx)
        if name:
            return self.client.get_collection(name=name)
        if not create:
            return None
        name = f"guild{ctx.guild_id}_user{ctx.user_id}"
        collection = self.client.get_or_create_collection(name=name)
        self.registry.set_collection(ctx, name)
        return collection
