from __future__ import annotations

import asyncio
import logging
from typing import MutableMapping

logger = logging.getLogger(__name__)


async def run_polling_supervisor(
    dispatcher,
    bot,
    polling_status: MutableMapping[str, bool],
    *,
    initial_retry_delay: float = 5.0,
    max_retry_delay: float = 60.0,
) -> None:
    """Keep Telegram polling alive and leave process signals to the ASGI server.

    aiogram's default signal handlers can stop polling on SIGTERM while the
    FastAPI/Uvicorn process is still serving HTTP health requests. Disabling
    those handlers lets Uvicorn shut the whole process down cleanly, while
    this supervisor restarts polling after unexpected task exits or errors.
    """
    retry_delay = initial_retry_delay

    while True:
        polling_status["active"] = False
        try:
            logger.info("Starting supervised Telegram polling")
            polling_status["active"] = True
            await dispatcher.start_polling(bot, handle_signals=False)
            logger.error(
                "Telegram polling exited unexpectedly; restarting in %.1f seconds",
                retry_delay,
            )
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception(
                "Telegram polling crashed; restarting in %.1f seconds",
                retry_delay,
            )
        finally:
            polling_status["active"] = False

        await asyncio.sleep(retry_delay)
        retry_delay = min(retry_delay * 2, max_retry_delay)
