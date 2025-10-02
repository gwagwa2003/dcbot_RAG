from __future__ import annotations

from discord import app_commands

from ..services import BotServices
from .ask import register_ask
from .clear import register_clear


def register_commands(tree: app_commands.CommandTree, services: BotServices) -> None:
    register_ask(tree, services)
    register_clear(tree, services)
