"""TAJ DONATOR on free Hugging Face ZeroGPU.

Gradio is the Space SDK entrypoint (required by ZeroGPU). The actual storefront
and aiohttp API remain custom code; Gradio Server exposes them on one origin.
Telegram bots and the API share the existing database and run in a side thread.
"""
import asyncio
import logging
import os
import threading
from pathlib import Path

# The aiohttp API listens privately; Gradio owns the public HF port.
os.environ["PUBLIC_URL"] = ""
os.environ["PORT"] = os.getenv("TAJ_BACKEND_PORT", "7861")

import aiohttp
from aiohttp import web
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from gradio import Server
import spaces

import main as bot_main
from bot.config import config
from bot.services.wallet_api import register_wallet_api
from bot.services.registration import run_verification_bot

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("taj_donator.space")
WEB_ROOT = Path(__file__).resolve().parent / "web"
BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = int(os.environ["PORT"])
backend_ready = threading.Event()
backend_error = None


async def _health(_request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "service": "TAJ DONATOR", "api": "v1"})


async def serve_backend() -> None:
    """Run the existing aiohttp API and both Telegram bots on a private port."""
    global backend_error
    required = {
        "BOT_TOKEN": config.bot_token,
        "VERIFICATION_BOT_TOKEN": config.verification_bot_token,
        "DATABASE_URL": config.database_url,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise RuntimeError("Missing Hugging Face Space secrets: " + ", ".join(missing))
    if not config.admin_user_ids and not config.admin_chat_id:
        raise RuntimeError("Set ADMIN_USER_IDS or ADMIN_CHAT_ID in Hugging Face Space secrets")

    await bot_main._acquire_single_instance_lock()
    shop_bot = Bot(token=config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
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
            raise RuntimeError("VERIFICATION_BOT_TOKEN does not belong to @" + expected_username)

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
                    log.warning("Shop bot is not an admin in %s channel (%s)", label, member.status)
            except Exception:
                log.exception("Could not verify shop bot permissions in %s channel", label)

        verification_task = asyncio.create_task(run_verification_bot(verification_bot))
        web_app = web.Application(client_max_size=8 * 1024 * 1024)
        register_wallet_api(web_app, shop_bot)
        web_app.router.add_get("/health", _health)
        runner = web.AppRunner(web_app, access_log=log)
        await runner.setup()
        site = web.TCPSite(runner, host=BACKEND_HOST, port=BACKEND_PORT)
        await site.start()
        log.info("Private TAJ DONATOR API listening on %s:%s", BACKEND_HOST, BACKEND_PORT)
        backend_ready.set()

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


def _backend_thread() -> None:
    global backend_error
    try:
        asyncio.run(serve_backend())
    except BaseException as exc:
        backend_error = exc
        log.exception("TAJ DONATOR backend failed to start")
        backend_ready.set()


server = Server(
    title="TAJ DONATOR API",
    summary="TAJ DONATOR storefront and Telegram-backed API",
    version="1.0.0",
)


# ZeroGPU requires a Gradio app with at least one @spaces.GPU function.
# This compatibility probe is never called by the storefront; no GPU is used
# for authentication, catalog, wallet, orders, or Telegram bot operations.
@server.api(name="zerogpu_compatibility_probe", api_visibility="private")
@spaces.GPU
def zerogpu_compatibility_probe():
    return "TAJ DONATOR runs its business API on CPU."


@server.api_route(
    "/api/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
)
async def api_proxy(path: str, request: Request):
    if not backend_ready.is_set():
        return JSONResponse(
            {"error": "backend_starting", "message": "Сервер ҳоло оғоз шуда истодааст."},
            status_code=503,
        )
    if backend_error is not None:
        return JSONResponse(
            {"error": "backend_start_failed", "message": "Backend оғоз нашуд. Secrets ва логҳои Space-ро санҷед."},
            status_code=503,
        )

    url = f"http://{BACKEND_HOST}:{BACKEND_PORT}/api/{path}"
    if request.url.query:
        url += "?" + request.url.query
    excluded = {"host", "content-length", "connection", "transfer-encoding", "accept-encoding"}
    headers = {k: v for k, v in request.headers.items() if k.lower() not in excluded}
    body = await request.body()
    timeout = aiohttp.ClientTimeout(total=45, connect=8)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.request(
                request.method, url, headers=headers,
                data=body if body else None, allow_redirects=False,
            ) as upstream:
                payload = await upstream.read()
                response_headers = {
                    k: v for k, v in upstream.headers.items()
                    if k.lower() not in {
                        "content-length", "connection", "transfer-encoding",
                        "content-encoding", "keep-alive",
                    }
                }
                return Response(
                    content=payload,
                    status_code=upstream.status,
                    headers=response_headers,
                )
    except (aiohttp.ClientError, asyncio.TimeoutError):
        log.exception("API proxy could not reach the private backend")
        return JSONResponse(
            {"error": "api_upstream_unavailable", "message": "API-и дохилӣ дастнорас аст."},
            status_code=502,
        )


@server.get("/health")
async def public_health():
    if backend_error is not None:
        return JSONResponse({"ok": False, "error": "backend_start_failed"}, status_code=503)
    if not backend_ready.is_set():
        return JSONResponse({"ok": False, "status": "starting"}, status_code=503)
    try:
        timeout = aiohttp.ClientTimeout(total=5)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(f"http://{BACKEND_HOST}:{BACKEND_PORT}/health") as response:
                data = await response.json()
                return JSONResponse(data, status_code=response.status)
    except Exception:
        return JSONResponse({"ok": False, "error": "backend_unavailable"}, status_code=503)


@server.get("/")
async def homepage():
    return FileResponse(WEB_ROOT / "index.html")


if __name__ == "__main__":
    worker = threading.Thread(target=_backend_thread, name="taj-donator-backend", daemon=True)
    worker.start()
    backend_ready.wait(timeout=90)
    if backend_error is not None:
        raise RuntimeError("TAJ DONATOR backend failed") from backend_error
    if not backend_ready.is_set():
        raise RuntimeError("TAJ DONATOR backend startup timed out")

    # Launch the Gradio/ZeroGPU-compatible public server first. Mount the
    # storefront afterwards so Gradio's own internal API routes stay intact.
    server.launch(
        server_name="0.0.0.0",
        server_port=7860,
        prevent_thread_lock=True,
        ssr_mode=False,
        show_error=True,
    )
    server.mount("/", StaticFiles(directory=str(WEB_ROOT), html=True), name="taj-donator-web")
    threading.Event().wait()
