from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

from ..paths import UserContext


class Registry:
    """SQLite-backed registry for collections and stored files."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS collections (
                    guild_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    collection_name TEXT NOT NULL,
                    PRIMARY KEY (guild_id, user_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    document_id TEXT NOT NULL,
                    path TEXT NOT NULL,
                    checksum TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
        finally:
            conn.close()

    def get_collection(self, ctx: UserContext) -> Optional[str]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT collection_name FROM collections WHERE guild_id=? AND user_id=?",
                (ctx.guild_id, ctx.user_id),
            ).fetchone()
        return row[0] if row else None

    def set_collection(self, ctx: UserContext, collection_name: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "REPLACE INTO collections (guild_id, user_id, collection_name) VALUES (?, ?, ?)",
                (ctx.guild_id, ctx.user_id, collection_name),
            )
            conn.commit()

    def remove_collection(self, ctx: UserContext) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM collections WHERE guild_id=? AND user_id=?",
                (ctx.guild_id, ctx.user_id),
            )
            conn.commit()

    def add_file(self, ctx: UserContext, document_id: str, path: Path, checksum: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO files (guild_id, user_id, document_id, path, checksum, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    ctx.guild_id,
                    ctx.user_id,
                    document_id,
                    str(path),
                    checksum,
                    datetime.utcnow().isoformat(),
                ),
            )
            conn.commit()

    def list_files(self, ctx: UserContext) -> Iterable[tuple[str, str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT document_id, path, checksum FROM files WHERE guild_id=? AND user_id=? ORDER BY created_at DESC",
                (ctx.guild_id, ctx.user_id),
            ).fetchall()
        return rows

    def remove_files(self, ctx: UserContext) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM files WHERE guild_id=? AND user_id=?",
                (ctx.guild_id, ctx.user_id),
            )
            conn.commit()

    def has_checksum(self, ctx: UserContext, checksum: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM files WHERE guild_id=? AND user_id=? AND checksum=? LIMIT 1",
                (ctx.guild_id, ctx.user_id, checksum),
            ).fetchone()
        return bool(row)
