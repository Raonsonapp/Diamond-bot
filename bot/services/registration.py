"""Telegram OTP delivery bot for TAJ DONATOR website registration."""
import asyncio
import hashlib
import logging
import secrets
import time

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import CommandStart
from aiogram.filters.command import CommandObject
from aiogram.types import Message
from aiogram.exceptions import (
    TelegramConflictError,
    TelegramNetworkError,
    TelegramRetryAfter,
    TelegramServerError,
)

from bot.db.models import RegistrationChallenge
from bot.db.session import get_session

log = logging.getLogger(__name__)
router = Router()


@router.message(CommandStart())
async def start_registration(message: Message, command: CommandObject) -> None:
    args = (command.args or "").strip()
    if not args.startswith("reg_"):
        await message.answer("Салом! Барои бақайдгирӣ аз сомонаи TAJ DONATOR оғоз кун ва тугмаи «Гирифтани рамз»-ро пахш намо.")
        return
    nonce = args[4:]
    if not nonce or len(nonce) > 128:
        await message.answer("Пайванди бақайдгирӣ нодуруст аст. Аз сомона аз нав оғоз кун.")
        return
    challenge_hash = hashlib.sha256(nonce.encode()).hexdigest()
    now = int(time.time())
    async with get_session() as session:
        challenge = await session.get(RegistrationChallenge, challenge_hash)
        if challenge is None or challenge.expires_at < now or challenge.consumed_at is not None:
            await message.answer("Ин дархост гузаштааст. Ба сомонаи TAJ DONATOR баргашта, рамзи нав гир.")
            return
        if challenge.telegram_user_id and challenge.telegram_user_id != message.from_user.id:
            await message.answer("Ин дархост ба ҳисоби дигари Telegram пайваст шудааст. Аз сомона дархости нав соз.")
            return
        if challenge.sent_at and now - challenge.sent_at < 60 and challenge.otp_hash:
            await message.answer("Рамз аллакай фиристода шудааст. Паёми болоиро санҷ ва онро дар сомона ворид кун.")
            return
        code = f"{secrets.randbelow(1_000_000):06d}"
        challenge.telegram_user_id = message.from_user.id
        challenge.username = (message.from_user.username or "")[:64] or None
        challenge.full_name = (message.from_user.full_name or "")[:128] or None
        try:
            photos = await message.bot.get_user_profile_photos(message.from_user.id, limit=1)
            challenge.photo_file_id = photos.photos[0][-1].file_id if photos.total_count and photos.photos else None
        except Exception:
            log.exception("Could not read Telegram profile photo for user %s", message.from_user.id)
        challenge.otp_hash = hashlib.sha256((challenge_hash + ":" + code).encode()).hexdigest()
        challenge.sent_at = now
        challenge.attempts = 0
        phone = challenge.phone or ""
        await session.commit()
    masked_phone = (phone[:4] + "••••" + phone[-2:]) if len(phone) >= 8 else "рақами воридшуда"
    await message.answer(
        "🔐 <b>Рамзи тасдиқи TAJ DONATOR</b>\n\n"
        f"📱 Рақам: <code>{masked_phone}</code>\n"
        f"<code>{code}</code>\n\n"
        "Ин рамз 10 дақиқа эътибор дорад. Онро танҳо дар сомонаи расмии TAJ DONATOR ворид кун. Ба ҳеҷ кас нафирист."
    )


async def run_verification_bot(bot: Bot) -> None:
    """Run OTP bot with an explicit getUpdates loop and transient recovery.

    Dispatcher.start_polling() performs an initial get_me() inside its
    internal polling task. In this Space that startup request can be
    disconnected by the outbound network and escape the task lifecycle.
    Using get_updates() directly keeps every Telegram request inside this
    retry loop, so a temporary disconnect cannot terminate the Space.
    """
    dp = Dispatcher()
    dp.include_router(router)
    offset = None
    backoff = 2
    allowed_updates = dp.resolve_used_update_types()
    webhook_checked = False

    while True:
        try:
            if not webhook_checked:
                webhook = await bot.get_webhook_info()
                if webhook.url:
                    log.warning(
                        "Verification bot had an old webhook configured; removing it "
                        "without dropping pending updates"
                    )
                    await bot.delete_webhook(drop_pending_updates=False)
                webhook_checked = True

            updates = await bot.get_updates(
                offset=offset,
                timeout=25,
                request_timeout=35,
                allowed_updates=allowed_updates,
            )
            backoff = 2

            for update in updates:
                try:
                    await dp.feed_update(bot, update)
                except asyncio.CancelledError:
                    raise
                except Exception:
                    log.exception(
                        "Verification update dispatch failed; update_id=%s",
                        update.update_id,
                    )
                    # Do not advance the offset: Telegram can redeliver this update.
                    await asyncio.sleep(1)
                    break
                else:
                    offset = update.update_id + 1

        except TelegramConflictError:
            log.exception(
                "Verification bot stopped: Telegram 409 conflict. "
                "Another active server is using VERIFICATION_BOT_TOKEN."
            )
            raise

        except TelegramRetryAfter as exc:
            delay = max(1, int(exc.retry_after))
            log.warning("Verification bot rate limited; retrying in %ss", delay)
            await asyncio.sleep(delay)

        except (TelegramNetworkError, TelegramServerError) as exc:
            log.warning(
                "Verification bot Telegram connection failed: %s; retrying in %ss",
                exc,
                backoff,
            )
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)
