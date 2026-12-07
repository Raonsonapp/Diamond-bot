"""TAJ DONATOR Hugging Face Space: one process for website API and Telegram bots.

The storefront is served from /web, wallet/auth/order endpoints use the same
SQLAlchemy database as the Telegram shop bot, and both Telegram bots poll from
this single Space process. No Render service is involved.
"""
import asyncio
import logging
import os
from pathlib import Path

os.environ["PUBLIC_URL"] = ""
os.environ["PORT"] = os.getenv("PORT", "7860")

from aiohttp import web
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

import main as bot_main
from bot.config import config
from bot.services.wallet_api import register_wallet_api
from bot.services.registration import run_verification_bot

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("taj_donator.space")
WEB_ROOT = Path(__file__).resolve().parent / "web"


async def _health(_request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "service": "TAJ DONATOR", "api": "v1"})


async def _static_file(request: web.Request) -> web.StreamResponse:
    raw = request.match_info.get("path", "")
    candidate = (WEB_ROOT / raw).resolve()
    try:
        candidate.relative_to(WEB_ROOT.resolve())
    except ValueError:
        raise web.HTTPForbidden()
    if not raw:
        candidate = WEB_ROOT / "index.html"
    if candidate.is_file():
        return web.FileResponse(candidate)
    # API typos must stay JSON/404 instead of returning storefront HTML.
    if raw.startswith("api/"):
        raise web.HTTPNotFound(text="API endpoint not found")
    # Client-side navigation: unknown page paths return the storefront.
    return web.FileResponse(WEB_ROOT / "index.html")


async def serve() -> None:
    required = {
        "BOT_TOKEN": config.bot_token,
        "VERIFICATION_BOT_TOKEN": config.verification_bot_token,
        "DATABASE_URL": config.database_url,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise RuntimeError(
            "Missing Hugging Face Space secrets: " + ", ".join(missing)
        )
    if not config.admin_user_ids and not config.admin_chat_id:
        raise RuntimeError("Set ADMIN_USER_IDS or ADMIN_CHAT_ID in Hugging Face Space secrets")

    await bot_main._acquire_single_instance_lock()
    shop_bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    verification_bot = None
    verification_task = None
    runner = None
    try:
        await bot_main.init_db()
        await bot_main.initialize_custom_emoji_icons(shop_bot)
        dispatcher = bot_main.build_dispatcher()
        await bot_main._set_bot_commands(shop_bot)

        verification_bot = Bot(
            token=config.verification_bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        shop_identity, verification_identity = await asyncio.gather(
            shop_bot.get_me(), verification_bot.get_me()
        )
        expected_username = config.verification_bot_username.lstrip("@").casefold()
        actual_username = (verification_identity.username or "").casefold()
        if expected_username and actual_username != expected_username:
            raise RuntimeError(
                "VERIFICATION_BOT_TOKEN does not belong to @" + expected_username
            )
        log.info(
            "Telegram bots validated: shop=@%s verification=@%s",
            shop_identity.username, verification_identity.username,
        )
        for channel_id, label in (
            (config.shop_channel_id, "news"),
            (config.review_channel_id, "reviews"),
        ):
            try:
                member = await shop_bot.get_chat_member(channel_id, shop_identity.id)
                if member.status not in ("administrator", "creator"):
                    log.warning("Shop bot is not an admin in %s channel (%s)", label, channel_id)
            except Exception:
                log.exception("Could not verify shop bot permissions in %s channel", label)
        verification_task = asyncio.create_task(run_verification_bot(verification_bot))
        log.info("Website Telegram OTP bot started")

        web_app = web.Application(client_max_size=8 * 1024 * 1024)
        register_wallet_api(web_app, shop_bot)
        web_app.router.add_get("/health", _health)
        web_app.router.add_get("/", _static_file)
        web_app.router.add_get("/{path:.*}", _static_file)

        runner = web.AppRunner(web_app, access_log=log)
        await runner.setup()
        site = web.TCPSite(runner, host="0.0.0.0", port=config.port)
        await site.start()
        log.info("TAJ DONATOR website + /api/v1 listening on 0.0.0.0:%s", config.port)

        # Keep Telegram shop polling and the public HTTP API alive in this same
        # event loop and same Hugging Face Space container.
        await bot_main.run_polling(shop_bot, dispatcher)
    finally:
        if runner is not None:
            await runner.cleanup()
        if verification_task is not None:
            verification_task.cancel()
            try:
                await verification_task
            except asyncio.CancelledError:
                pass
        if verification_bot is not None:
            await verification_bot.session.close()
        await shop_bot.session.close()
        await bot_main._release_single_instance_lock()


if __name__ == "__main__":
    asyncio.run(serve())
