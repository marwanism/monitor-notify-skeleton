"""Discord bot factory.

`create_bot` is the single entry point that builds the client, wires
the notifier and consumer, registers the framework's event handlers
and commands, and optionally registers discovery modules and the
subscription module. It returns a configured `commands.Bot` that the
caller runs with `bot.run(TOKEN)`.

Why the consumer is constructed here rather than passed in:

  The notifier needs a reference to the bot. The events module needs
  a reference to the consumer. Passing the consumer in from outside
  forces the caller to construct the bot, then the notifier, then the
  consumer, then hand the consumer back to a second registration
  function. Building it in one place keeps the wiring local and
  eliminates the risk of the caller forgetting a step.

Roles:

  Only the `discord` and `combined` roles call this function. The
  `monitor` role has no Discord client.
"""
from __future__ import annotations

import logging
from typing import List, Optional, Sequence

import discord
from discord.ext import commands

from ..config import ALERT_CLAIM_TIMEOUT_SECONDS, ALERT_CONSUMER_BATCH_SIZE, CONTAINER_ID
from ..interfaces.discovery import BaseDiscovery
from ..notifications.consumer import NotificationConsumer
from ..notifications.discord import DiscordNotifier
from ..persistence.base import Database
from .commands_core import register_core_commands
from .events import register_events

logger = logging.getLogger(__name__)


def create_bot(
    *,
    database: Database,
    discovery_modules: Optional[Sequence[BaseDiscovery]] = None,
    consumer_id: Optional[str] = None,
) -> commands.Bot:
    """Build and configure the Discord client."""

    intents = discord.Intents.default()
    intents.message_content = True
    intents.members = True

    bot = commands.Bot(command_prefix="!", intents=intents)

    # ------------------------------------------------------------------
    # Notification pipeline
    # ------------------------------------------------------------------

    notifier = DiscordNotifier(bot)
    consumer = NotificationConsumer(
        repository=database.notifications,
        notifier=notifier,
        consumer_id=consumer_id or CONTAINER_ID,
        batch_size=ALERT_CONSUMER_BATCH_SIZE,
        claim_timeout_seconds=ALERT_CLAIM_TIMEOUT_SECONDS,
    )

    # ------------------------------------------------------------------
    # Events (on_ready, error handler, alert consumer task)
    # ------------------------------------------------------------------

    register_events(bot, consumer=consumer)

    # ------------------------------------------------------------------
    # Core commands (always present)
    # ------------------------------------------------------------------

    register_core_commands(bot)

    # ------------------------------------------------------------------
    # Discovery modules (implementation-provided)
    # ------------------------------------------------------------------

    registered_discovery: List[str] = []
    for module in (discovery_modules or []):
        try:
            module.register(bot)
            registered_discovery.append(
                getattr(module, "source_key", type(module).__name__)
            )
        except Exception:
            logger.exception(
                "Failed to register discovery module %s.",
                type(module).__name__,
            )

    if registered_discovery:
        logger.info(
            "Registered discovery modules: %s",
            ", ".join(registered_discovery),
        )

    # ------------------------------------------------------------------
    # Subscriptions (optional, opt-in)
    # ------------------------------------------------------------------

    try:
        from ..config import ENABLE_SUBSCRIPTIONS
    except Exception:
        ENABLE_SUBSCRIPTIONS = False

    if ENABLE_SUBSCRIPTIONS:
        try:
            from ..subscriptions.commands import (
                register_subscription_commands,
            )
            register_subscription_commands(bot)
            logger.info("Registered subscription commands.")
        except Exception:
            logger.exception("Failed to register subscription commands.")

    return bot