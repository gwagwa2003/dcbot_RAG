from __future__ import annotations

from pathlib import Path
from dataclasses import dataclass


@dataclass(frozen=True)
class UserContext:
    guild_id: int
    user_id: int

    @property
    def key(self) -> str:
        return f"{self.guild_id}:{self.user_id}"


def guild_root(base: Path, guild_id: int) -> Path:
    path = base / str(guild_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def user_root(base: Path, ctx: UserContext) -> Path:
    path = guild_root(base, ctx.guild_id) / str(ctx.user_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def raw_files_dir(base: Path, ctx: UserContext) -> Path:
    path = user_root(base, ctx) / "raw"
    path.mkdir(parents=True, exist_ok=True)
    return path


def logs_dir(base: Path) -> Path:
    path = base / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def registry_path(base: Path) -> Path:
    return base / "index.db"
