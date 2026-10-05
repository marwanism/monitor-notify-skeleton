#!/usr/bin/env python3
"""Entry point for a monitor-notify application.

The skeleton's job here is minimal: load the implementation and delegate
to the role-appropriate runtime. Until the runtime lands (commit 2),
this prints the resolved configuration so the package can be sanity
checked in isolation.

Usage:
    IMPLEMENTATION=stub python main.py
    SERVICE_ROLE=monitor IMPLEMENTATION=stub python main.py
"""

from __future__ import annotations


def main() -> int:
    from monitor_notify.core.config import (
        DATABASE_BACKEND,
        IMPLEMENTATION,
        SERVICE_ROLE,
    )
    from monitor_notify.core.logging_config import logger

    logger.info(
        "monitor-notify starting (role=%s implementation=%s backend=%s)",
        SERVICE_ROLE,
        IMPLEMENTATION or "(none)",
        DATABASE_BACKEND,
    )
    logger.info(
        "Core interfaces loaded. Runtime dispatch is not yet implemented; "
        "see the next commit."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())