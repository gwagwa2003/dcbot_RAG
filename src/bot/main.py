from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import List

import discord
from discord import app_commands

from .commands import register_commands
from .config import Settings, load_settings
from .ingestion.parsers import UnsupportedFileError
from .paths import UserContext, raw_files_dir
from .services import BotServices, IndexResult

logger = logging.getLogger(__name__)

_FILENAME_SANITISE = re.compile(r"[^A-Za-z0-9._-]")


class RagBot(discord.Client):
    def __init__(self, services: BotServices) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.services = services
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self) -> None:
        register_commands(self.tree, self.services)
        guild_ids = self.services.settings.guild_ids
        if guild_ids:
            for guild_id in guild_ids:
                guild = discord.Object(id=guild_id)
                self.tree.copy_global_to(guild=guild)
                await self.tree.sync(guild=guild)
                logger.info("Slash commands synchronised for guild %s", guild_id)
        else:
            await self.tree.sync()
            logger.info("Slash commands synchronised globally")

    async def on_ready(self) -> None:
        logger.info("Bot connected as %s", self.user)

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if not message.attachments:
            return

        ctx = self._context_from_message(message)
        statuses: List[str] = []

        for attachment in message.attachments:
            if attachment.size > self.services.settings.max_file_size_bytes:
                limit_mb = self.services.settings.max_file_size_bytes // (1024 * 1024)
                statuses.append(f"{attachment.filename}: exceeds size limit of {limit_mb} MB.")
                continue

            safe_name = _safe_filename(attachment.filename)
            raw_dir = raw_files_dir(self.services.settings.data_root, ctx)
            dest_path = raw_dir / f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{safe_name}"

            try:
                await attachment.save(dest_path)
            except Exception:  # noqa: BLE001
                logger.exception("Failed to save attachment")
                statuses.append(f"{attachment.filename}: failed to download.")
                continue

            try:
                result = await asyncio.to_thread(
                    self.services.index_file,
                    ctx,
                    dest_path,
                    {
                        "channel_id": str(message.channel.id),
                        "message_id": str(message.id),
                        "uploaded_at": datetime.utcnow().isoformat(),
                    },
                )
            except UnsupportedFileError:
                statuses.append(f"{attachment.filename}: unsupported file type.")
                dest_path.unlink(missing_ok=True)
                continue
            except Exception:  # noqa: BLE001
                logger.exception("Failed to index attachment")
                statuses.append(f"{attachment.filename}: ingestion failed.")
                dest_path.unlink(missing_ok=True)
                continue

            statuses.append(_format_index_result(attachment.filename, dest_path, result))
            if result.duplicate:
                dest_path.unlink(missing_ok=True)

        if statuses:
            await message.channel.send("\n".join(statuses), reference=message)

    def _context_from_message(self, message: discord.Message) -> UserContext:
        guild_id = message.guild.id if message.guild else message.author.id
        return UserContext(guild_id=guild_id, user_id=message.author.id)


def _safe_filename(name: str) -> str:
    base = _FILENAME_SANITISE.sub("_", name)
    return base[:180] if len(base) > 180 else base


def _format_index_result(filename: str, path: Path, result: IndexResult) -> str:
    if result.duplicate:
        return f"{filename}: already indexed previously."
    if result.empty:
        path.unlink(missing_ok=True)
        return f"{filename}: no readable text detected."
    return f"{filename}: indexed {result.chunk_count} chunks."


def run(settings: Settings | None = None) -> None:
    config = settings or load_settings()
    services = BotServices.initialise(config)
    bot = RagBot(services)
    bot.run(config.discord_token)


if __name__ == "__main__":
    run()
