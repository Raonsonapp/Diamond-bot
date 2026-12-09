"""TAJ DONATOR ZeroGPU-compatible Gradio Server.

Gradio Server provides the Hugging Face Gradio SDK required by ZeroGPU.
The existing aiohttp API and Telegram polling workers run in-process on a
private loopback port; the public FastAPI/Gradio server serves the storefront
and proxies same-origin API requests to that backend.
"""
import asyncio
import concurrent.futures
import logging
import atexit
import os
import threading
from pathlib import Path

# Keep the shop bot in polling mode; the internal API is not a Telegram webhook.
os.environ["PUBLIC_URL"] = ""
os.environ["PORT"] = os.getenv("PORT", "7860")

# Import before application dependencies so ZeroGPU can initialize its runtime.
import spaces

from gradio import Server
import httpx
from aiohttp import web as aiohttp_web
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramNetworkError
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response

import main as bot_main
from bot.config import config
from bot.services.wallet_api import register_wallet_api
from bot.services.registration import run_verification_bot

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("taj_donator.zerogpu")

ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"
INTERNAL_API_HOST = "127.0.0.1"
# Gradio reserves 7860 for the public server and 7861 for its internal
# process/API channel. Never bind the private wallet API to either port.
_requested_internal_port = int(os.getenv("TAJ_INTERNAL_API_PORT", "7862"))
if _requested_internal_port in {7860, 7861}:
    log.warning(
        "TAJ_INTERNAL_API_PORT=%s is reserved by Gradio; using 7862 instead",
        _requested_internal_port,
    )
    _requested_internal_port = 7862
INTERNAL_API_PORT = _requested_internal_port
HOP_BY_HOP = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailers", "transfer-encoding", "upgrade", "host",
}

shop_bot = None
verification_bot = None
shop_task = None
verification_task = None
legacy_task = None
backend_runner = None
startup_complete = False
startup_stage = "starting"


async def _start_private_api():
    global backend_runner
    backend = aiohttp_web.Application(client_max_size=8 * 1024 * 1024)
    register_wallet_api(backend, shop_bot, verification_bot)

    async def health(_request):
        return aiohttp_web.json_response({
            "ok": True,
            "service": "TAJ DONATOR",
            "api": "v1",
            "shop_bot": bool(shop_task and not shop_task.done()),
            "verification_bot": bool(verification_task and not verification_task.done()),
        })

    backend.router.add_get("/health", health)
    backend_runner = aiohttp_web.AppRunner(backend, access_log=log)
    await backend_runner.setup()
    site = aiohttp_web.TCPSite(
        backend_runner, host=INTERNAL_API_HOST, port=INTERNAL_API_PORT
    )
    await site.start()
    log.info("Private wallet API listening on %s:%s", INTERNAL_API_HOST, INTERNAL_API_PORT)

async def run_legacy_redirect_bot(token: str) -> None:
    """Redirect every incoming message on the old public bot to the new bot."""
    bot = Bot(token=token)
    dispatcher = Dispatcher()
    router = Router()

    @router.message()
    async def redirect_to_new_bot(message: Message) -> None:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(
                text="🚀 Ба боти нави TAJ DONATOR",
                url="https://t.me/TAJ_DONATOR_BOT",
            )
        ]])
        await message.answer(
            "📢 <b>Боти TAJ DONATOR нав шуд!</b>\n\n"
            "Барои идомаи истифодаи хизматрасониҳо ва сабти фармоиш, "
            "лутфан ба боти нави расмии мо гузаред.\n\n"
            "Тугмаи зерро пахш кунед:",
            reply_markup=keyboard,
        )

    dispatcher.include_router(router)
    try:
        identity = await _get_telegram_identity_with_retry(bot, "legacy redirect bot")
        actual_username = (identity.username or "").casefold()
        if actual_username != "ff_margedar_bot":
            raise RuntimeError(
                "LEGACY_BOT_TOKEN must belong to @FF_MARGEDAR_BOT; "
                "the configured token belongs to @" + (identity.username or "unknown")
            )

        webhook = await bot.get_webhook_info()
        if webhook.url:
            log.warning(
                "Legacy bot has an active webhook (%s); removing it before polling",
                webhook.url,
            )
            await bot.delete_webhook(drop_pending_updates=False)

        allowed_updates = dispatcher.resolve_used_update_types()
        log.info(
            "Legacy redirect bot authenticated as @%s (id=%s); polling started; allowed_updates=%s",
            identity.username, identity.id, allowed_updates,
        )
        await dispatcher.start_polling(
            bot,
            allowed_updates=allowed_updates,
            close_bot_session=False,
            handle_signals=False,
        )
        log.warning("Legacy redirect polling stopped normally")
    except asyncio.CancelledError:
        log.info("Legacy redirect bot polling cancelled during shutdown")
        raise
    except Exception:
        log.exception("Legacy redirect bot crashed; inspect token, webhook, or polling conflict")
        raise
    finally:
        await bot.session.close()

async def _get_telegram_identity_with_retry(bot: Bot, label: str, attempts: int = 6):
    """Retry temporary Telegram API/network failures during Space startup."""
    delays = (3, 5, 10, 15, 20)
    for attempt in range(1, attempts + 1):
        try:
            return await asyncio.wait_for(bot.get_me(), timeout=30)
        except TelegramNetworkError as exc:
            if attempt >= attempts:
                log.error(
                    "Telegram API remains unreachable for %s after %s attempts: %s",
                    label, attempts, exc,
                )
                raise
            delay = delays[min(attempt - 1, len(delays) - 1)]
            log.warning(
                "Telegram network unavailable for %s (attempt %s/%s); retrying in %ss: %s",
                label, attempt, attempts, delay, exc,
            )
            await asyncio.sleep(delay)


async def _startup():
    global shop_bot, verification_bot, shop_task, verification_task, legacy_task, startup_complete, startup_stage

    startup_stage = "checking_secrets"
    log.info("Startup stage: checking required secrets")
    required = {
        "BOT_TOKEN": config.bot_token,
        "VERIFICATION_BOT_TOKEN": config.verification_bot_token,
        "DATABASE_URL": config.database_url,
        "LEGACY_BOT_TOKEN": os.getenv("LEGACY_BOT_TOKEN", "").strip(),
    }
    missing = [key for key, value in required.items() if not value]
    if missing:
        raise RuntimeError("Missing Hugging Face Space secrets: " + ", ".join(missing))
    if not config.admin_user_ids and not config.admin_chat_id:
        raise RuntimeError("Set ADMIN_USER_IDS or ADMIN_CHAT_ID in Space secrets")

    startup_stage = "acquiring_instance_lock"
    log.info("Startup stage: acquiring single-instance lock")
    await asyncio.wait_for(bot_main._acquire_single_instance_lock(), timeout=190)
    try:
        startup_stage = "connecting_telegram"
        log.info("Startup stage: creating Telegram clients")
        shop_bot = Bot(
            token=config.bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        verification_bot = Bot(
            token=config.verification_bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )

        startup_stage = "database_initialization"
        log.info("Startup stage: initializing database (60s limit)")
        await asyncio.wait_for(bot_main.init_db(), timeout=60)

        startup_stage = "telegram_configuration"
        log.info("Startup stage: initializing bot icons and commands")
        await asyncio.wait_for(bot_main.initialize_custom_emoji_icons(shop_bot), timeout=30)
        dispatcher = bot_main.build_dispatcher()
        await asyncio.wait_for(bot_main._set_bot_commands(shop_bot), timeout=30)

        startup_stage = "telegram_identity_check"
        log.info("Startup stage: checking Telegram bot identities")
        shop_identity, verification_identity = await asyncio.gather(
            _get_telegram_identity_with_retry(shop_bot, "shop bot"),
            _get_telegram_identity_with_retry(verification_bot, "verification bot"),
        )
        if (shop_identity.username or "").casefold() != "taj_donator_bot":
            raise RuntimeError(
                "BOT_TOKEN must belong to @TAJ_DONATOR_BOT; "
                "the configured token belongs to @" + (shop_identity.username or "unknown")
            )
        expected = config.verification_bot_username.lstrip("@").casefold()
        actual = (verification_identity.username or "").casefold()
        if expected and actual != expected:
            raise RuntimeError(
                f"VERIFICATION_BOT_TOKEN belongs to @{actual}, expected @{expected}"
            )

        for channel_id, label in (
            (config.shop_channel_id, "news"),
            (config.review_channel_id, "reviews"),
        ):
            try:
                member = await shop_bot.get_chat_member(channel_id, shop_identity.id)
                if member.status not in ("administrator", "creator"):
                    log.warning("Shop bot is not admin in %s channel (%s)", label, channel_id)
                else:
                    log.info("Shop bot channel permission verified: %s", label)
            except Exception:
                log.exception("Could not verify shop bot permissions in %s channel", label)

        startup_stage = "starting_private_api"
        log.info("Startup stage: starting private website API")
        await _start_private_api()
        startup_stage = "starting_telegram_workers"
        log.info("Startup stage: starting Telegram polling workers")
        verification_task = asyncio.create_task(
            run_verification_bot(verification_bot), name="telegram-registration-bot"
        )
        shop_task = asyncio.create_task(
            bot_main.run_polling(shop_bot, dispatcher), name="telegram-shop-bot"
        )
        legacy_task = asyncio.create_task(
            run_legacy_redirect_bot(os.getenv("LEGACY_BOT_TOKEN", "").strip()),
            name="telegram-legacy-redirect-bot",
        )
        startup_complete = True
        startup_stage = "ready"
        log.info(
            "TAJ DONATOR ready: website, wallet API, shop bot @%s, verification bot @%s",
            shop_identity.username, verification_identity.username,
        )
    except Exception:
        failed_stage = startup_stage
        startup_stage = "failed"
        log.exception("TAJ DONATOR startup failed at stage %s", failed_stage)
        await _shutdown()
        raise


async def _shutdown():
    global shop_bot, verification_bot, shop_task, verification_task, legacy_task
    global backend_runner, startup_complete

    startup_complete = False
    for task in (shop_task, verification_task, legacy_task):
        if task is not None and not task.done():
            task.cancel()
    for task in (shop_task, verification_task, legacy_task):
        if task is not None:
            try:
                await task
            except asyncio.CancelledError:
                pass
            except Exception:
                log.exception("Background Telegram task stopped with an error")
    shop_task = verification_task = legacy_task = None

    if backend_runner is not None:
        await backend_runner.cleanup()
        backend_runner = None
    if verification_bot is not None:
        await verification_bot.session.close()
        verification_bot = None
    if shop_bot is not None:
        await shop_bot.session.close()
        shop_bot = None
    await bot_main._release_single_instance_lock()


# This service is CPU-only (website, database API and Telegram polling).
# ZeroGPU nevertheless requires at least one decorated function at startup.
# It is never called, so it does not reserve GPU time or consume quota.
@spaces.GPU
def _zerogpu_platform_check():
    return None


# Gradio Server.launch() starts Gradio's own serving stack. In this Space's
# launcher, the FastAPI lifespan passed to Server is not entered, so relying
# on it silently leaves the website running while both Telegram workers stay
# stopped. Run the bot/API lifecycle on a dedicated persistent asyncio loop.
_background_loop = None
_background_thread = None
_background_loop_ready = threading.Event()


def _background_loop_main():
    global _background_loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    _background_loop = loop
    _background_loop_ready.set()
    try:
        loop.run_forever()
    finally:
        pending = asyncio.all_tasks(loop)
        for task in pending:
            task.cancel()
        if pending:
            loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
        loop.run_until_complete(loop.shutdown_asyncgens())
        loop.close()


def _start_background_services():
    global _background_thread
    if _background_thread and _background_thread.is_alive():
        return

    _background_thread = threading.Thread(
        target=_background_loop_main,
        name="taj-donator-async-services",
        daemon=True,
    )
    _background_thread.start()

    if not _background_loop_ready.wait(timeout=10):
        raise RuntimeError("Background asyncio loop did not start within 10 seconds")

    log.info("Scheduling TAJ DONATOR background startup before Gradio launch")
    # Do not block Gradio import while an older Space container is handing over
    # the PostgreSQL advisory lock. The website can start and the background
    # startup coroutine will continue waiting safely without duplicate polling.
    future = asyncio.run_coroutine_threadsafe(_startup(), _background_loop)

    def _report_startup_result(done_future):
        try:
            done_future.result()
        except concurrent.futures.CancelledError:
            log.info("TAJ DONATOR background startup was cancelled during shutdown")
        except Exception:
            log.exception("TAJ DONATOR background startup failed; website remains available")

    future.add_done_callback(_report_startup_result)


def _stop_background_services():
    loop = _background_loop
    if loop is None or not loop.is_running():
        return
    try:
        future = asyncio.run_coroutine_threadsafe(_shutdown(), loop)
        future.result(timeout=30)
    except Exception:
        log.exception("Error while shutting down TAJ DONATOR background services")
    finally:
        loop.call_soon_threadsafe(loop.stop)
        if _background_thread and _background_thread.is_alive():
            _background_thread.join(timeout=10)


atexit.register(_stop_background_services)


# Hugging Face's Gradio SDK imports app.py and then launches the exported
# Server object; it does not guarantee that this module is executed as
# __main__. Start the Telegram workers during Space module initialization.
# Keep ordinary CI/local imports side-effect free.
if os.getenv("SPACE_ID"):
    log.info("Hugging Face Space detected; initializing background services on import")
    _start_background_services()

app = Server()
# The storefront is hosted on Vercel while the private API is exposed through
# this Space's public FastAPI proxy. Allow only the known storefront origins.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://taj-donator-storefront.vercel.app",
        "https://taj-donator.ehsonmahmadmurodov.workers.dev",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "Idempotency-Key"],
    max_age=600,
)


@app.get("/health")
async def public_health():
    if not startup_complete:
        return JSONResponse({"ok": False, "service": "TAJ DONATOR", "state": startup_stage}, status_code=503)
    if not shop_task or shop_task.done() or not verification_task or verification_task.done():
        return JSONResponse(
            {"ok": False, "service": "TAJ DONATOR", "state": "telegram_worker_stopped"},
            status_code=503,
        )
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            upstream = await client.get(f"http://{INTERNAL_API_HOST}:{INTERNAL_API_PORT}/health")
        return Response(
            content=upstream.content,
            status_code=upstream.status_code,
            media_type="application/json",
            headers={"Cache-Control": "no-store"},
        )
    except Exception:
        log.exception("Private health endpoint unavailable")
        return JSONResponse({"ok": False, "service": "TAJ DONATOR", "state": "degraded"}, status_code=503)


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def proxy_api(path: str, request: Request):
    target = f"http://{INTERNAL_API_HOST}:{INTERNAL_API_PORT}/api/{path}"
    if request.url.query:
        target += "?" + request.url.query
    headers = {
        key: value for key, value in request.headers.items()
        if key.lower() not in HOP_BY_HOP and key.lower() != "content-length"
    }
    body = await request.body()
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(45.0, connect=8.0), follow_redirects=False) as client:
            upstream = await client.request(
                request.method, target, headers=headers,
                content=body if request.method not in {"GET", "HEAD"} else None,
            )
        response_headers = {
            key: value for key, value in upstream.headers.items()
            if key.lower() not in HOP_BY_HOP
            and key.lower() not in {"content-length", "content-encoding"}
        }
        response_headers["Cache-Control"] = "no-store"
        return Response(
            content=upstream.content,
            status_code=upstream.status_code,
            headers=response_headers,
        )
    except httpx.HTTPError:
        log.exception("API proxy failed for /api/%s", path)
        return JSONResponse(
            {"error": "api_upstream_unavailable", "message": "Хизматрасонии API ҳоло дастнорас аст."},
            status_code=502,
        )


@app.api_route("/api", methods=["GET", "POST", "OPTIONS"])
async def api_root():
    return JSONResponse({"error": "not_found"}, status_code=404)


@app.get("/")
async def homepage():
    return FileResponse(WEB_ROOT / "index.html")


@app.get("/{path:path}")
async def static_or_spa(path: str):
    if path.startswith(("api/", "health")):
        return JSONResponse({"error": "not_found"}, status_code=404)
    candidate = (WEB_ROOT / path).resolve()
    try:
        candidate.relative_to(WEB_ROOT.resolve())
    except ValueError:
        return JSONResponse({"error": "forbidden"}, status_code=403)
    if candidate.is_file():
        return FileResponse(candidate)
    return FileResponse(WEB_ROOT / "index.html")


if __name__ == "__main__":
    _start_background_services()
    app.launch(server_name="0.0.0.0", server_port=7860, show_error=True)
