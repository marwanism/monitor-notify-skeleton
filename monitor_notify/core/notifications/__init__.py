"""Notification delivery pipeline.

The pipeline has three parts:

  1. The polling engine's evaluator decides a notification is warranted
     and calls `notifier.build_payload(watch, observation, reason)`.
  2. The engine hands the payload to the notification repository, which
     stores it in the queue.
  3. The consumer (this package) claims batches from the queue,
     delivers them via the notifier's async `deliver()`, and marks them
     delivered or releases the claim for retry.

The consumer and the notifier are decoupled: the consumer takes any
BaseNotifier, and the notifier does not know about the queue. This lets
an implementation swap delivery targets (Discord, Slack, email) by
providing a different notifier, without touching the consumer.

The default notifier shipped with the skeleton renders a payload as a
Discord embed. The default consumer calls it from an async loop that
main.py wires into the Discord client's task scheduler.
"""

from .consumer import NotificationConsumer
from .discord import DiscordNotifier

__all__ = ["DiscordNotifier", "NotificationConsumer"]