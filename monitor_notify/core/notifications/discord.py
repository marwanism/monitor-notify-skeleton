"""Discord notifier.

Renders a notification payload as a Discord embed and sends it to the
channel recorded on the notification row.

The payload shape is documented here rather than enforced by types, so
an implementation that overrides `build_payload` can produce a different
shape and this notifier will still render it (unknown keys are ignored).
Recognised keys:

    title        str   -- embed title (defaults to watch name)
    description  str   -- embed body text
    url          str   -- makes the title a link
    image_url    str   -- embed thumbnail
    color        int   -- RGB int (default 0x4CAF50, green)
    fields       list  -- [{"name": str, "value": str, "inline": bool}]
    footer       str   -- embed footer text

Channel resolution:

    The notification's `channel_id` is used as-is if set. If it is
    unset, `deliver()` returns False. The skeleton does not enforce a
    default channel; the discovery module is expected to record a
    channel on every watch at creation time.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

import discord

from ..interfaces.notifier import BaseNotifier
from ..models import Notification, Observation, Watch

logger = logging.getLogger(__name__)

DEFAULT_COLOR = 0x4CAF50  # green
MAX_FIELDS = 25
MAX_FIELD_VALUE_CHARS = 1024


def _short(text: str, limit: int = MAX_FIELD_VALUE_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def _render_field_value(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, float):
        # Render floats without a trailing .0 when they look like whole
        # numbers, and with two decimals otherwise. Handles prices.
        if value.is_integer():
            return str(int(value))
        return f"{value:,.2f}"
    return str(value)


async def _resolve_channel(bot: discord.Client, channel_id: str) -> Optional[discord.abc.Messageable]:
    """Return the channel or thread for a channel id, or None if it cannot
    be resolved. Uses the cache first, then a fetch."""
    try:
        channel = bot.get_channel(int(channel_id))
        if channel is not None:
            return channel
        return await bot.fetch_channel(int(channel_id))
    except (ValueError, discord.NotFound, discord.Forbidden, discord.HTTPException):
        logger.exception("Unable to resolve Discord channel %s", channel_id)
        return None


class DiscordNotifier(BaseNotifier):
    """Delivers notifications as Discord embeds."""

    def __init__(self, bot: discord.Client) -> None:
        self._bot = bot

    # ------------------------------------------------------------------
    # Payload construction
    # ------------------------------------------------------------------

    def build_payload(
        self,
        watch: Watch,
        observation: Observation,
        reason: Optional[str],
    ) -> dict[str, Any]:
        """Build a Discord-embed-shaped payload from the watch and
        observation. Called by the polling engine when the evaluator
        returns notify=True.

        The item's `data` dict is flattened into embed fields. Nested
        dicts and lists are rendered as JSON-ish strings; None values
        are skipped. Field order follows the dict's iteration order.
        """
        fields: list[dict[str, Any]] = []
        for key, value in (observation.item.data or {}).items():
            rendered = _render_field_value(value)
            if rendered is None or rendered == "":
                continue
            fields.append({
                "name": str(key).replace("_", " ").title(),
                "value": _short(rendered),
                "inline": True,
            })
            if len(fields) >= MAX_FIELDS:
                break

        return {
            "title": observation.item.title or watch.name,
            "description": reason or None,
            "url": observation.item.url,
            "image_url": observation.item.image_url,
            "color": DEFAULT_COLOR,
            "fields": fields,
            "footer": "monitor-notify",
        }

    # ------------------------------------------------------------------
    # Delivery
    # ------------------------------------------------------------------

    async def deliver(self, notification: Notification) -> bool:
        """Send the notification as a Discord embed.

        Returns True on success, False on any recoverable failure.
        A False return releases the claim so the next consumer
        iteration retries; a persistent failure (deleted channel,
        missing permissions) will therefore retry until an operator
        intervenes. That is the intended behaviour: notifications are
        not silently dropped.
        """
        channel_id = notification.channel_id
        if not channel_id:
            logger.error(
                "Notification %s has no channel_id; cannot deliver.",
                notification.id,
            )
            return False

        channel = await _resolve_channel(self._bot, channel_id)
        if channel is None:
            return False

        embed = self._build_embed(notification.payload)

        try:
            await channel.send(embed=embed)
            return True
        except (discord.Forbidden, discord.HTTPException):
            logger.exception(
                "Failed to send notification %s to channel %s",
                notification.id, channel_id,
            )
            return False

    # ------------------------------------------------------------------
    # Embed construction
    # ------------------------------------------------------------------

    @staticmethod
    def _build_embed(payload: dict[str, Any]) -> discord.Embed:
        embed = discord.Embed(
            title=payload.get("title") or "Notification",
            description=payload.get("description") or None,
            url=payload.get("url") or None,
            color=int(payload.get("color") or DEFAULT_COLOR),
            timestamp=discord.utils.utcnow(),
        )

        image_url = payload.get("image_url")
        if image_url:
            embed.set_thumbnail(url=image_url)

        for field in (payload.get("fields") or [])[:MAX_FIELDS]:
            name = field.get("name")
            value = field.get("value")
            if not name or not value:
                continue
            embed.add_field(
                name=str(name)[:256],
                value=str(value),
                inline=bool(field.get("inline", True)),
            )

        footer = payload.get("footer")
        if footer:
            embed.set_footer(text=str(footer)[:2048])

        return embed