from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
from typing import Optional, Tuple

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Runtime configuration loaded from environment variables."""

    discord_token: str
    gemini_api_key: str
    gemini_model: str
    embedding_model: str
    max_file_size_bytes: int
    data_root: Path
    log_level: str = "INFO"
    guild_ids: Tuple[int, ...] = ()


def load_settings(env_path: Optional[Path] = None) -> Settings:
    """Load configuration values from a .env file and environment variables."""

    if env_path:
        load_dotenv(dotenv_path=env_path)
    else:
        load_dotenv()

    discord_token = _require_env("DISCORD_TOKEN")
    gemini_api_key = _require_env("GEMINI_API_KEY")
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
    embedding_model = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    max_file_size_bytes = int(os.getenv("MAX_FILE_SIZE_BYTES", str(10 * 1024 * 1024)))
    data_root = Path(os.getenv("DATA_ROOT", "data"))
    log_level = os.getenv("LOG_LEVEL", "INFO")
    guild_ids = _parse_guild_ids(os.getenv("GUILD_IDS", ""))

    data_root.mkdir(parents=True, exist_ok=True)

    return Settings(
        discord_token=discord_token,
        gemini_api_key=gemini_api_key,
        gemini_model=gemini_model,
        embedding_model=embedding_model,
        max_file_size_bytes=max_file_size_bytes,
        data_root=data_root,
        log_level=log_level,
        guild_ids=guild_ids,
    )


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Environment variable {name} is required.")
    return value


def _parse_guild_ids(raw: str) -> Tuple[int, ...]:
    parts = [segment.strip() for segment in raw.split(",") if segment.strip()]
    ids: list[int] = []
    for part in parts:
        try:
            ids.append(int(part))
        except ValueError as exc:  # pragma: no cover - config parsing defensive path
            raise RuntimeError(f"GUILD_IDS must be a comma-separated list of integers, got: {part}") from exc
    return tuple(ids)
