"""Telegram OTP delivery bot for TAJ DONATOR website registration."""
import hashlib
import logging
import secrets
import time

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import CommandStart
from aiogram.filters.command import CommandObject
from aiogram.types import Message
from sqlalchemy import select

from bot.config import config
from bot.db.models import RegistrationChallenge
from bot.db.session import get_session

log = logging.getLogger(__name__)
router = Router()


@router.message(CommandStart())
async def start_registration(message: Message, command: CommandObject) -> None:
    args = (command.args or "").strip()
    if not args.startswith("reg_"):
        await message.answer(
            "Салом! Барои бақайдгирӣ аз сомонаи TAJ DONATOR оғоз кун ва "
            "тугмаи «Гирифтани рамз»-ро пахш намо."
        )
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
        challenge.otp_hash = hashlib.sha256((challenge_hash + ":" + code).encode()).hexdigest()
        challenge.sent_at = now
        challenge.attempts = 0
        await session.commit()

    await message.answer(
        "🔐 <b>Рамзи тасдиқи TAJ DONATOR</b>\n\n"
        f"<code>{code}</code>\n\n"
        "Ин рамз 10 дақиқа эътибор дорад. Онро танҳо дар сомонаи расмии "
        "TAJ DONATOR ворид кун. Ба ҳеҷ кас нафирист."
    )


async def run_verification_bot(bot: Bot) -> None:
    """Run a separate polling worker for the dedicated OTP bot token."""
    dp = Dispatcher()
    dp.include_router(router)
    webhook = await bot.get_webhook_info()
    if webhook.url:
        await bot.delete_webhook(drop_pending_updates=False)
    log.info("Starting TAJ DONATOR verification bot polling")
    await dp.start_polling(
        bot,
        allowed_updates=dp.resolve_used_update_types(),
        handle_signals=False,
        close_bot_session=False,
    )
