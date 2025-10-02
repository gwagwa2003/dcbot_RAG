import pytest

from bot.ingestion.chunker import Chunker


def test_chunker_returns_empty_for_blank_text():
    chunker = Chunker()
    assert chunker.build_chunks("   ", {"source_name": "test"}, "doc") == []


def test_chunker_metadata_contains_chunk_id():
    chunker = Chunker(chunk_tokens=64, overlap_tokens=16)
    text = "Lorem ipsum dolor sit amet, consectetur adipiscing elit. " * 10
    chunks = chunker.build_chunks(text, {"source_name": "test"}, "doc")
    assert chunks
    assert chunks[0].metadata["chunk_id"].startswith("doc_")


def test_invalid_overlap_raises():
    with pytest.raises(ValueError):
        Chunker(chunk_tokens=200, overlap_tokens=400)
