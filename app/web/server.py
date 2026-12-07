from __future__ import annotations

import hmac
import logging
from collections.abc import MutableMapping

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, Response

from app.config import Settings

logger = logging.getLogger(__name__)


def create_web_app(
    settings: Settings,
    bot,
    dispatcher,
    polling_status: MutableMapping[str, bool] | None = None,
) -> FastAPI:
    web_app = FastAPI(title="Numbers to Words Converter")
    polling_status = polling_status if polling_status is not None else {"active": False}

    def bot_ready() -> bool:
        # Webhook mode is ready once the lifespan successfully configured the
        # webhook. In polling mode, only report ready while the supervisor
        # currently has an active aiogram polling task.
        if settings.webhook_url and not settings.polling:
            return True
        return bool(polling_status.get("active", False))

    @web_app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @web_app.head("/health")
    async def health_head() -> Response:
        return Response(status_code=200)

    @web_app.get("/healthz")
    async def healthz() -> dict[str, str]:
        # Liveness endpoint for external uptime monitors. Keep this separate
        # from /ready so a transient Telegram API outage does not make the
        # HTTP process look dead.
        return {"status": "ok"}

    @web_app.head("/healthz")
    async def healthz_head() -> Response:
        return Response(status_code=200)

    @web_app.get("/ready")
    async def ready() -> dict[str, str]:
        if not bot_ready():
            raise HTTPException(status_code=503, detail="Telegram polling is not active")
        return {"status": "ready"}

    @web_app.head("/ready")
    async def ready_head() -> Response:
        return Response(status_code=200 if bot_ready() else 503)

    @web_app.post("/telegram/webhook")
    async def telegram_webhook(request: Request, x_telegram_bot_api_secret_token: str | None = Header(default=None)) -> JSONResponse:
        if settings.webhook_secret and not hmac.compare_digest(
            x_telegram_bot_api_secret_token or "", settings.webhook_secret
        ):
            raise HTTPException(status_code=403, detail="Invalid webhook secret")
        from aiogram.types import Update

        update = Update.model_validate(await request.json(), context={"bot": bot})
        await dispatcher.feed_update(bot, update)
        return JSONResponse({"ok": True})

    return web_app
