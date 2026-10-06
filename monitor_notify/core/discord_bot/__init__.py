"""Discord bot: client factory, event handlers, and core commands.

Only the Discord container runs this module. Combined mode and
discord-only mode both call `create_bot`, which:

  1. Builds the discord.py client with the required intents.
  2. Constructs a `DiscordNotifier` bound to the client.
  3. Constructs a `NotificationConsumer` over that notifier and the
     process-wide notification repository.
  4. Registers events (`on_ready`, `on_app_command_error`, the alert
     consumer task).
  5. Registers the core commands (`/report`, `/health`).
  6. If discovery modules are provided, registers each one.
  7. If subscriptions are enabled, registers the subscription module.

The returned bot is handed to `bot.run(TOKEN)` by main.py.
"""

from .client import create_bot
from .events import register_events
from .commands_core import register_core_commands

__all__ = [
    "create_bot",
    "register_core_commands",
    "register_events",
]