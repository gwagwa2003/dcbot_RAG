from __future__ import annotations

import asyncio
import logging

import discord
from discord import app_commands

from ..paths import UserContext
from ..services import BotServices

logger = logging.getLogger(__name__)


def register_ask(tree: app_commands.CommandTree, services: BotServices) -> None:
    @tree.command(name="ask", description="Ask a question using your uploaded files")
    @app_commands.describe(question="Question to answer using your uploaded files")
    async def ask_command(interaction: discord.Interaction, question: str) -> None:
        await interaction.response.defer(thinking=True)
        ctx = _context_from_interaction(interaction)
        logger.info("/ask invoked | user=%s guild=%s", ctx.user_id, ctx.guild_id)
        try:
            answer = await asyncio.to_thread(services.rag.ask, ctx, question)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to generate answer")
            await interaction.followup.send(
                "Sorry, something went wrong while generating the answer. Please try again later.",
                ephemeral=True,
            )
            return
        await interaction.followup.send(answer)


def _context_from_interaction(interaction: discord.Interaction) -> UserContext:
    guild_id = interaction.guild_id or interaction.user.id
    return UserContext(guild_id=guild_id, user_id=interaction.user.id)
