from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import shutil

from .config import Settings
from .ingestion.service import IngestionService
from .logging_config import configure_logging
from .paths import UserContext, logs_dir, registry_path, user_root
from .rag.llm import GeminiClient
from .rag.pipeline import RAGPipeline
from .vectorstore.chroma_store import ChromaVectorStore
from .vectorstore.embeddings import EmbeddingService
from .vectorstore.registry import Registry


@dataclass(frozen=True)
class IndexResult:
    source_name: str
    chunk_count: int
    duplicate: bool = False
    empty: bool = False


@dataclass
class BotServices:
    settings: Settings
    ingestion: IngestionService
    embedder: EmbeddingService
    registry: Registry
    vector_store: ChromaVectorStore
    rag: RAGPipeline

    @classmethod
    def initialise(cls, settings: Settings) -> "BotServices":
        log_dir = logs_dir(settings.data_root)
        configure_logging(settings.log_level, log_dir)

        registry = Registry(registry_path(settings.data_root))
        vector_store_root = Path(settings.data_root) / "vectorstore"
        embedder = EmbeddingService(settings.embedding_model)
        vector_store = ChromaVectorStore(vector_store_root, registry)
        ingestion = IngestionService()
        llm = GeminiClient(settings.gemini_api_key, settings.gemini_model)
        rag = RAGPipeline(llm=llm, vector_store=vector_store, embedder=embedder)

        return cls(
            settings=settings,
            ingestion=ingestion,
            embedder=embedder,
            registry=registry,
            vector_store=vector_store,
            rag=rag,
        )

    def index_file(self, ctx: UserContext, path: Path, extra_metadata: Optional[dict[str, str]] = None) -> IndexResult:
        document, chunks = self.ingestion.process(path, extra_metadata or {})

        if self.registry.has_checksum(ctx, document.document_id):
            return IndexResult(source_name=document.source_name, chunk_count=0, duplicate=True)

        if not chunks:
            self.registry.add_file(ctx, document.document_id, path, document.document_id)
            return IndexResult(source_name=document.source_name, chunk_count=0, empty=True)

        embeddings = self.embedder.embed_documents(chunk.text for chunk in chunks)
        self.vector_store.add_chunks(ctx, chunks, embeddings)
        self.registry.add_file(ctx, document.document_id, path, document.document_id)
        return IndexResult(source_name=document.source_name, chunk_count=len(chunks))

    def clear_user(self, ctx: UserContext) -> None:
        self.vector_store.clear(ctx)
        self.registry.remove_files(ctx)
        path = user_root(self.settings.data_root, ctx)
        if path.exists():
            shutil.rmtree(path)
