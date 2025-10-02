from __future__ import annotations

import asyncio
import logging

import discord
from discord import app_commands

from ..paths import UserContext
from ..services import BotServices

logger = logging.getLogger(__name__)


def register_clear(tree: app_commands.CommandTree, services: BotServices) -> None:
    @tree.command(name="clear", description="Remove all of your uploaded files and knowledge")
    async def clear_command(interaction: discord.Interaction) -> None:
        await interaction.response.defer(thinking=True, ephemeral=True)
        ctx = _context_from_interaction(interaction)
        logger.info("/clear invoked | user=%s guild=%s", ctx.user_id, ctx.guild_id)
        try:
            await asyncio.to_thread(services.clear_user, ctx)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to clear user data")
            await interaction.followup.send(
                "Unable to clear your data right now. Please try again later.",
                ephemeral=True,
            )
            return
        await interaction.followup.send("Your uploaded files and embeddings have been cleared.", ephemeral=True)


def _context_from_interaction(interaction: discord.Interaction) -> UserContext:
    guild_id = interaction.guild_id or interaction.user.id
    return UserContext(guild_id=guild_id, user_id=interaction.user.id)
