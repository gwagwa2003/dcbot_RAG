from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


@dataclass(slots=True)
class IngestedDocument:
    """Represents a single parsed document ready for embedding."""

    document_id: str
    source_path: Path
    source_name: str
    text: str
    metadata: Dict[str, Any]
    created_at: datetime


@dataclass(slots=True)
class TextChunk:
    chunk_id: str
    text: str
    metadata: Dict[str, Any]
