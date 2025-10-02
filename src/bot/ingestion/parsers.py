from __future__ import annotations

import json
import mimetypes
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict

import pandas as pd
from docx import Document as DocxDocument
from pypdf import PdfReader

from .models import IngestedDocument


SUPPORTED_EXTENSIONS = {
    ".txt",
    ".md",
    ".pdf",
    ".docx",
    ".csv",
    ".json",
}


class UnsupportedFileError(Exception):
    pass


def parse_file(path: Path) -> IngestedDocument:
    """Parse a supported file into an `IngestedDocument`."""

    if not path.exists():
        raise FileNotFoundError(path)

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileError(f"Unsupported file type: {suffix}")

    parser = _PARSERS[suffix]
    text, metadata = parser(path)

    return IngestedDocument(
        document_id=_checksum(path),
        source_path=path,
        source_name=path.name,
        text=_normalise_text(text),
        metadata={**metadata, "mime": mimetypes.guess_type(path.name)[0] or "application/octet-stream"},
        created_at=datetime.utcnow(),
    )


def _parse_plain(path: Path) -> tuple[str, Dict[str, str]]:
    data = path.read_text(encoding="utf-8", errors="ignore")
    return data, {}


def _parse_pdf(path: Path) -> tuple[str, Dict[str, str]]:
    reader = PdfReader(str(path))
    pages = []
    for index, page in enumerate(reader.pages):
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    text = "\n".join(pages)
    return text, {"page_count": str(len(pages))}


def _parse_docx(path: Path) -> tuple[str, Dict[str, str]]:
    document = DocxDocument(str(path))
    paragraphs = [para.text for para in document.paragraphs]
    return "\n".join(paragraphs), {"paragraphs": str(len(paragraphs))}


def _parse_csv(path: Path) -> tuple[str, Dict[str, str]]:
    df = pd.read_csv(path)
    return df.to_csv(index=False), {"rows": str(len(df)), "columns": str(len(df.columns))}


def _parse_json(path: Path) -> tuple[str, Dict[str, str]]:
    data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
    if isinstance(data, (dict, list)):
        flattened = json.dumps(data, ensure_ascii=False, indent=2)
    else:
        flattened = str(data)
    return flattened, {"json_type": type(data).__name__}


_PARSERS: Dict[str, Callable[[Path], tuple[str, Dict[str, str]]]] = {
    ".txt": _parse_plain,
    ".md": _parse_plain,
    ".pdf": _parse_pdf,
    ".docx": _parse_docx,
    ".csv": _parse_csv,
    ".json": _parse_json,
}


def _normalise_text(text: str) -> str:
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


def _checksum(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8192), b""):
            sha.update(chunk)
    return sha.hexdigest()
