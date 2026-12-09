"""Authenticated customer API: wallet balance, product catalog and wallet-paid orders."""
import asyncio
import hashlib
import json
import logging
import os
import hmac
import time
import base64
import html
from datetime import datetime, timezone

from aiohttp import web
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from bot.db.models import (
    ApiOrderRequest, CustomerApiKey, Order, OrderStatus, Product, ProductCategory,
    RegistrationChallenge, User, WalletTransaction, WalletTopupRequest, FFDeviceSettings,
)
from bot.db.session import get_session
from bot.config import config
from bot.formatting import format_price

log = logging.getLogger(__name__)


def _normalize_phone(value: str) -> str:
    digits = "".join(ch for ch in (value or "") if ch.isdigit())
    if digits.startswith("00"):
        digits = digits[2:]
    if len(digits) == 9:
        digits = "992" + digits
    return digits


def _session_secret() -> bytes:
    from bot.config import config
    if not config.bot_token:
        raise RuntimeError("BOT_TOKEN is required for website session signing")
    return hashlib.sha256(("taj-donator-web-session:" + config.bot_token).encode()).digest()


def _read_web_session(request: web.Request) -> int | None:
    import base64, json, time, hmac
    token = request.cookies.get("td_session", "")
    try:
        payload_part, signature = token.split(".", 1)
        expected = hmac.new(_session_secret(), payload_part.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4)))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        uid = int(payload["uid"])
        return uid if uid > 0 else None
    except Exception:
        return None


def _make_web_session(user_id: int, username: str | None, full_name: str | None) -> str:
    import base64, json, time, hmac
    payload = {"uid": user_id, "username": username, "name": full_name, "exp": int(time.time()) + 60 * 60 * 24 * 14}
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode()
    part = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    sig = hmac.new(_session_secret(), part.encode(), hashlib.sha256).hexdigest()
    return part + "." + sig


async def _authenticate(request: web.Request) -> int | None:
    # Website session cookie is signed by this bot server; browser never receives
    # a reusable Telegram bot token or a customer's private API key.
    session_user = _read_web_session(request)
    if session_user is not None:
        return session_user
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    raw = auth[7:].strip()
    if not raw or len(raw) > 200:
        return None
    digest = hashlib.sha256(raw.encode()).hexdigest()
    async with get_session() as session:
        result = await session.execute(
            select(CustomerApiKey).where(
                CustomerApiKey.key_hash == digest,
                CustomerApiKey.revoked_at.is_(None),
            )
        )
        key = result.scalar_one_or_none()
        return key.user_id if key else None


_ADMIN_ATTEMPTS: dict[str, list[float]] = {}


def _admin_session_token(phone: str) -> str:
    payload = {"role": "admin", "phone": phone, "exp": int(time.time()) + 8 * 60 * 60}
    raw = json.dumps(payload, separators=(",", ":")).encode()
    part = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    sig = hmac.new(_session_secret(), part.encode(), hashlib.sha256).hexdigest()
    return part + "." + sig


def _is_admin(request: web.Request) -> bool:
    token = request.cookies.get("td_admin", "")
    try:
        part, signature = token.split(".", 1)
        expected = hmac.new(_session_secret(), part.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return False
        payload = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
        return payload.get("role") == "admin" and payload.get("phone") == os.getenv("TAJ_ADMIN_PHONE", "") and int(payload.get("exp", 0)) >= int(time.time())
    except Exception:
        return False


async def api_admin_session_from_customer(request: web.Request) -> web.Response:
    """Upgrade an already verified admin customer session to the admin cookie."""
    user_id = await _authenticate(request)
    configured_phone = os.getenv("TAJ_ADMIN_PHONE", "")
    if user_id is None or not configured_phone:
        return web.json_response({"error": "admin_required"}, status=401)
    async with get_session() as session:
        user = await session.get(User, user_id)
        if user is None or not user.phone or _normalize_phone(user.phone) != _normalize_phone(configured_phone):
            return web.json_response({"error": "admin_required"}, status=403)
    response = web.json_response({"ok": True})
    response.set_cookie("td_admin", _admin_session_token(configured_phone), httponly=True, secure=True, samesite="None", max_age=28800, path="/")
    return response

async def api_admin_login(request: web.Request) -> web.Response:
    # The phone and PIN are server-side environment secrets, never sent to the
    # browser bundle. This low-cost PIN option is intentionally single-admin.
    try:
        body = await request.json()
        phone = str(body.get("phone", "")).strip()
        pin = str(body.get("pin", "")).strip()
    except Exception:
        return web.json_response({"error": "invalid_request"}, status=400)
    configured_phone = os.getenv("TAJ_ADMIN_PHONE", "")
    configured_pin = os.getenv("TAJ_ADMIN_PIN", "")
    if not configured_phone or not configured_pin:
        return web.json_response({"error": "admin_login_not_configured"}, status=503)
    ip = request.headers.get("CF-Connecting-IP", request.remote or "unknown")
    now = time.time()
    attempts = [stamp for stamp in _ADMIN_ATTEMPTS.get(ip, []) if now - stamp < 900]
    if len(attempts) >= 5:
        _ADMIN_ATTEMPTS[ip] = attempts
        return web.json_response({"error": "too_many_attempts"}, status=429)
    if not hmac.compare_digest(phone, configured_phone) or not hmac.compare_digest(pin, configured_pin):
        attempts.append(now)
        _ADMIN_ATTEMPTS[ip] = attempts
        return web.json_response({"error": "invalid_credentials"}, status=401)
    _ADMIN_ATTEMPTS.pop(ip, None)
    response = web.json_response({"ok": True})
    response.set_cookie("td_admin", _admin_session_token(configured_phone), httponly=True, secure=True, samesite="None", max_age=28800, path="/")
    return response


async def api_admin_logout(request: web.Request) -> web.Response:
    response = web.json_response({"ok": True})
    response.del_cookie("td_admin", path="/")
    return response


async def api_admin_overview(request: web.Request) -> web.Response:
    if not _is_admin(request):
        return web.json_response({"error": "admin_required"}, status=401)
    async with get_session() as session:
        users_count = (await session.execute(select(User))).scalars().all()
        products = (await session.execute(select(Product).order_by(Product.id))).scalars().all()
        orders = (await session.execute(select(Order).order_by(Order.created_at.desc()).limit(100))).scalars().all()
        topups = (await session.execute(
            select(WalletTopupRequest).where(WalletTopupRequest.status == "pending")
            .order_by(WalletTopupRequest.created_at.asc()).limit(100)
        )).scalars().all()
        return web.json_response({
            "stats": {"users": len(users_count), "products": len(products), "orders": len(orders), "pending_topups": len(topups)},
            "products": [{"id": p.id, "name": p.display_name, "category": p.category.value, "quantity": p.total_diamonds, "price_somoni": p.price_somoni, "active": p.is_active} for p in products],
            "orders": [{"id": o.id, "user_id": o.user_id, "product_id": o.product_id, "recipient": o.ff_player_id, "amount_somoni": o.amount_somoni, "status": o.status.value, "created_at": o.created_at.isoformat() if o.created_at else None} for o in orders],
            "topups": [{"id": row.id, "user_id": row.user_id, "amount_somoni": round(float(row.amount_somoni), 2), "bank": row.bank or "dc", "proof_submitted": row.payment_reference == "web_proof_submitted", "created_at": row.created_at.isoformat() if row.created_at else None} for row in topups],
        })


async def api_admin_topup_action(request: web.Request) -> web.Response:
    """Admin reviews a real bank transfer; credit the wallet once only."""
    if not _is_admin(request):
        return web.json_response({"error": "admin_required"}, status=401)
    try:
        request_id = int(request.match_info["request_id"])
        body = await request.json()
        action = str(body.get("action", "")).strip().lower()
    except Exception:
        return web.json_response({"error": "invalid_request"}, status=400)
    if action not in ("approve", "reject"):
        return web.json_response({"error": "invalid_action"}, status=400)

    from datetime import datetime, timezone
    user_id = None
    amount = 0.0
    async with get_session() as session:
        locked = await session.execute(
            select(WalletTopupRequest).where(WalletTopupRequest.id == request_id).with_for_update()
        )
        topup = locked.scalar_one_or_none()
        if topup is None:
            return web.json_response({"error": "topup_not_found"}, status=404)
        if topup.status != "pending":
            return web.json_response({"error": "topup_already_processed", "status": topup.status}, status=409)
        if action == "approve":
            if topup.payment_reference != "web_proof_submitted":
                return web.json_response({"error": "receipt_not_submitted"}, status=409)
            user = await session.get(User, topup.user_id)
            if user is None:
                return web.json_response({"error": "account_not_found"}, status=404)
            ledger_ref = f"manual_topup:{topup.id}"
            existing = await session.execute(
                select(WalletTransaction).where(WalletTransaction.reference == ledger_ref)
            )
            if existing.scalar_one_or_none() is not None:
                return web.json_response({"error": "topup_already_credited"}, status=409)
            amount = round(float(topup.amount_somoni), 2)
            user.wallet_balance_somoni = round(float(user.wallet_balance_somoni or 0) + amount, 2)
            session.add(WalletTransaction(
                user_id=topup.user_id, amount_somoni=amount, kind="manual_topup",
                reference=ledger_ref, note=f"payment_ref:admin_verified_topup:{topup.id}",
            ))
            topup.status = "approved"
            topup.payment_reference = f"admin_verified_topup:{topup.id}"
            topup.approved_at = datetime.now(timezone.utc)
        else:
            topup.status = "rejected"
        user_id = topup.user_id
        await session.commit()

    try:
        if action == "approve":
            await request.app["telegram_bot"].send_message(
                user_id, f"✅ Пардохти шумо тасдиқ шуд! Ба баланс +{amount:.2f} сомонӣ илова шуд."
            )
        else:
            await request.app["telegram_bot"].send_message(
                user_id, f"❌ Дархости пуркунии баланс #{request_id} рад шуд. Барои маълумот ба дастгирӣ муроҷиат кунед."
            )
    except Exception:
        log.exception("Could not notify user %s about top-up #%s", user_id, request_id)
    return web.json_response({"ok": True, "request_id": request_id, "status": "approved" if action == "approve" else "rejected"})


async def api_admin_product_update(request: web.Request) -> web.Response:
    if not _is_admin(request):
        return web.json_response({"error": "admin_required"}, status=401)
    try:
        product_id = int(request.match_info["product_id"])
        body = await request.json()
        price = float(body.get("price_somoni"))
        active = bool(body.get("active", True))
        if price < 0 or price > 100000:
            raise ValueError
    except Exception:
        return web.json_response({"error": "invalid_product_update"}, status=400)
    async with get_session() as session:
        product = await session.get(Product, product_id)
        if product is None:
            return web.json_response({"error": "product_not_found"}, status=404)
        product.price_somoni = price
        product.is_active = active
        await session.commit()
    return web.json_response({"ok": True})


async def api_registration_start(request: web.Request) -> web.Response:
    """Create a short-lived challenge bound to the phone entered on the website."""
    import secrets
    if not config.verification_bot_token:
        return web.json_response({"error": "registration_bot_not_configured"}, status=503)
    try:
        body = await request.json()
        raw_phone = str(body.get("phone", "")).strip()
    except Exception:
        return web.json_response({"error": "invalid_request"}, status=400)
    # The phone number is collected only through Telegram request_contact.
    # Never trust a number typed into the website for identity verification.
    phone = None
    nonce = secrets.token_urlsafe(24)
    challenge_hash = hashlib.sha256(nonce.encode()).hexdigest()
    now = int(time.time())
    async with get_session() as session:
        session.add(RegistrationChallenge(
            challenge_hash=challenge_hash, phone=phone, expires_at=now + 600
        ))
        await session.commit()
    deep_link = f"https://t.me/{config.verification_bot_username}?start=reg_{nonce}"
    return web.json_response({"challenge": nonce, "verification_url": deep_link, "expires_in": 600})


async def api_registration_verify(request: web.Request) -> web.Response:
    """Verify the one-time code and establish the same signed website session."""
    body = await request.json()
    nonce = str(body.get("challenge", "")).strip()
    code = str(body.get("code", "")).strip()
    if not nonce or len(nonce) > 128 or not (len(code) == 6 and code.isdigit()):
        return web.json_response({"error": "invalid_code"}, status=400)
    challenge_hash = hashlib.sha256(nonce.encode()).hexdigest()
    now = int(time.time())
    async with get_session() as session:
        challenge = await session.get(RegistrationChallenge, challenge_hash)
        if challenge is None or challenge.consumed_at is not None or challenge.expires_at < now:
            return web.json_response({"error": "challenge_expired"}, status=410)
        if challenge.attempts >= 5 or not challenge.otp_hash or not challenge.telegram_user_id:
            return web.json_response({"error": "code_not_ready_or_locked"}, status=429)
        expected = hashlib.sha256((challenge_hash + ":" + code).encode()).hexdigest()
        if not hmac.compare_digest(expected, challenge.otp_hash):
            challenge.attempts += 1
            await session.commit()
            return web.json_response({"error": "invalid_code"}, status=401)
        user_id = int(challenge.telegram_user_id)
        username = challenge.username
        full_name = challenge.full_name or username or str(user_id)
        phone = challenge.phone
        photo_file_id = challenge.photo_file_id
        user = await session.get(User, user_id)
        if user is None:
            user = User(
                id=user_id, username=username, full_name=full_name,
                phone=phone, telegram_photo_file_id=photo_file_id,
            )
            session.add(user)
        else:
            user.username = username or user.username
            user.full_name = full_name or user.full_name
            user.phone = phone or user.phone
            user.telegram_photo_file_id = photo_file_id or user.telegram_photo_file_id
        challenge.consumed_at = now
        await session.commit()
    response = web.json_response({"ok": True, "user": {"id": user_id, "username": username, "name": full_name, "phone": phone, "is_admin": bool(phone and _normalize_phone(phone) == _normalize_phone(os.getenv("TAJ_ADMIN_PHONE", "")))}})
    response.set_cookie("td_session", _make_web_session(user_id, username, full_name), httponly=True, secure=True, samesite="None", max_age=1209600, path="/")
    return response


async def api_telegram_login(request: web.Request) -> web.Response:
    import time, hmac
    from bot.config import config
    forwarded_host = request.headers.get("X-Forwarded-Host", request.host)
    if request.headers.get("Origin") and request.headers.get("Origin") != f"https://{forwarded_host}":
        return web.json_response({"error": "origin_not_allowed"}, status=403)
    try:
        data = await request.json()
        if not isinstance(data, dict):
            raise ValueError
        auth_date = int(data.get("auth_date", 0))
        user_id = int(data.get("id", 0))
        supplied_hash = str(data.get("hash", ""))
    except (ValueError, TypeError):
        return web.json_response({"error": "invalid_login_payload"}, status=400)
    if not config.bot_token or not supplied_hash or user_id <= 0 or abs(int(time.time()) - auth_date) > 86400:
        return web.json_response({"error": "login_expired_or_invalid"}, status=401)
    check = "\n".join(f"{k}={data[k]}" for k in sorted(data) if k != "hash")
    secret = hashlib.sha256(config.bot_token.encode()).digest()
    expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, supplied_hash):
        return web.json_response({"error": "telegram_signature_invalid"}, status=401)
    username = str(data.get("username", ""))[:64] or None
    first = str(data.get("first_name", ""))[:64]
    last = str(data.get("last_name", ""))[:64]
    full_name = (first + " " + last).strip()[:128] or username or str(user_id)
    async with get_session() as session:
        user = await session.get(User, user_id)
        if user is None:
            user = User(id=user_id, username=username, full_name=full_name)
            session.add(user)
        else:
            user.username = username or user.username
            user.full_name = full_name or user.full_name
        await session.commit()
    response = web.json_response({"ok": True, "user": {"id": user_id, "username": username, "name": full_name}})
    response.set_cookie("td_session", _make_web_session(user_id, username, full_name), httponly=True, secure=True, samesite="Lax", max_age=1209600, path="/")
    return response


async def api_logout(request: web.Request) -> web.Response:
    response = web.json_response({"ok": True})
    response.del_cookie("td_session", path="/")
    return response


async def api_me(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    async with get_session() as session:
        user = await session.get(User, user_id)
        if user is None:
            return web.json_response({"error": "account_not_found"}, status=404)
        return web.json_response({
            "telegram_user_id": user_id,
            "username": user.username,
            "name": user.full_name,
            "phone": user.phone,
            "is_admin": bool(user.phone and _normalize_phone(user.phone) == _normalize_phone(os.getenv("TAJ_ADMIN_PHONE", ""))),
            "avatar_url": "/api/v1/me/avatar" if user.telegram_photo_file_id else None,
            "wallet_balance_somoni": round(float(user.wallet_balance_somoni or 0), 2),
            "currency": "TJS",
        })


async def api_me_avatar(request: web.Request) -> web.Response:
    """Stream the customer's Telegram profile photo without exposing bot tokens."""
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    async with get_session() as session:
        user = await session.get(User, user_id)
        photo_file_id = user.telegram_photo_file_id if user else None
    if not photo_file_id:
        return web.json_response({"error": "avatar_not_found"}, status=404)
    verification_bot = request.app.get("verification_bot")
    if verification_bot is None:
        return web.json_response({"error": "avatar_service_unavailable"}, status=503)
    try:
        telegram_file = await verification_bot.get_file(photo_file_id)
        content = await verification_bot.download_file(telegram_file.file_path)
        if content is None:
            raise RuntimeError("Telegram returned an empty profile photo")
        body = content.getvalue() if hasattr(content, "getvalue") else content.read()
        return web.Response(
            body=body,
            content_type="image/jpeg",
            headers={"Cache-Control": "private, max-age=3600"},
        )
    except Exception:
        log.exception("Could not stream Telegram avatar for user %s", user_id)
        return web.json_response({"error": "avatar_unavailable"}, status=502)


_PLAYER_VALIDATE_ATTEMPTS: dict[str, list[float]] = {}

async def api_validate_player(request: web.Request) -> web.Response:
    """Public, rate-limited player lookup using the same FazerCards helper as the bot."""
    try:
        body = await request.json()
        game = str(body.get("game", "")).strip().lower()
        player_id = str(body.get("player_id", "")).strip()
    except Exception:
        return web.json_response({"error": "invalid_request"}, status=400)
    if game not in {"freefire", "ffid"}:
        return web.json_response({"error": "validation_not_supported", "message": "Санҷиши ин бозӣ ҳоло дастгирӣ намешавад."}, status=422)
    if not player_id.isdigit() or not 5 <= len(player_id) <= 16:
        return web.json_response({"error": "invalid_player_id"}, status=400)
    ip = request.headers.get("CF-Connecting-IP", request.remote or "unknown")
    now = time.time()
    attempts = [stamp for stamp in _PLAYER_VALIDATE_ATTEMPTS.get(ip, []) if now - stamp < 60]
    if len(attempts) >= 12:
        _PLAYER_VALIDATE_ATTEMPTS[ip] = attempts
        return web.json_response({"error": "rate_limited"}, status=429)
    attempts.append(now)
    _PLAYER_VALIDATE_ATTEMPTS[ip] = attempts
    try:
        from bot.handlers.customer import _try_validate_player_id
        result = await _try_validate_player_id("free_fire", player_id)
    except Exception:
        log.exception("FazerCards player validation failed")
        return web.json_response({"error": "provider_unavailable"}, status=503)
    if not result or result.get("unavailable"):
        return web.json_response({"error": "provider_unavailable", "message": "Хизматрасонии санҷиши никнейм ҳоло дастнорас аст."}, status=503)
    if result.get("valid") is not True:
        return web.json_response({"error": "player_not_found", "message": "ID тасдиқ нашуд. ID-ро санҷед."}, status=404)
    player_name = str(result.get("player_name") or "").strip()
    if not player_name:
        return web.json_response({"error": "nickname_missing", "message": "FazerCards ID-ро тасдиқ кард, аммо никнеймро барнагардонд."}, status=502)
    return web.json_response({"valid": True, "player_name": player_name, "region": result.get("region"), "game": game})

async def api_products(request: web.Request) -> web.Response:
    # Product names, quantities and public retail prices are storefront data.
    # Keep the catalog readable before Telegram sign-in; wallet and orders
    # remain protected by _authenticate on their own endpoints.
    async with get_session() as session:
        result = await session.execute(
            select(Product).where(Product.is_active.is_(True)).order_by(Product.id)
        )
        products = list(result.scalars().all())
    return web.json_response({
        "products": [{
            "id": p.id, "name": p.display_name, "category": p.category.value,
            "quantity": p.total_diamonds, "price_somoni": round(p.price_somoni, 2),
        } for p in products]
    })


def _valid_recipient(product: Product, recipient: str) -> bool:
    if product.category in (ProductCategory.DIAMONDS, ProductCategory.BIGO_LIVE, ProductCategory.FF_INDONESIA, ProductCategory.PUBG_MOBILE):
        return recipient.isdigit() and 5 <= len(recipient) <= 15
    recipient = recipient.removeprefix("@")
    return 5 <= len(recipient) <= 32 and recipient.replace("_", "").isalnum()


async def _fulfill_after_response(bot, order_id: int) -> None:
    try:
        from bot.services.fulfillment import confirm_and_deliver
        await confirm_and_deliver(bot, order_id, payment_reference="wallet_api")
    except Exception:
        log.exception("Wallet API order %s fulfillment failed; admin must inspect", order_id)


async def api_create_order(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)

    idem = request.headers.get("Idempotency-Key", "").strip()
    if not idem or len(idem) > 128:
        return web.json_response({"error": "Idempotency-Key header (1-128 chars) is required"}, status=400)
    try:
        body = await request.json()
        if not isinstance(body, dict):
            return web.json_response({"error": "JSON object required"}, status=400)
        product_id = int(body.get("product_id"))
        recipient = str(body.get("recipient", "")).strip()
    except (ValueError, TypeError, json.JSONDecodeError):
        return web.json_response({"error": "invalid_json_or_product_id"}, status=400)
    if not recipient or len(recipient) > 32:
        return web.json_response({"error": "invalid_recipient"}, status=400)

    order_id = None
    existing_order = False
    async with get_session() as session:
        # Idempotency: same key can replay the original result, never charge twice.
        existing = await session.execute(select(ApiOrderRequest).where(
            ApiOrderRequest.user_id == user_id,
            ApiOrderRequest.idempotency_key == idem,
        ))
        old = existing.scalar_one_or_none()
        if old is not None:
            if old.product_id != product_id or old.recipient != recipient:
                return web.json_response({"error": "idempotency_key_reused_with_different_payload"}, status=409)
            order_id = old.order_id
            existing_order = True
        else:
            product = await session.get(Product, product_id)
            if product is None or not product.is_active:
                return web.json_response({"error": "product_not_found_or_inactive"}, status=404)
            if not _valid_recipient(product, recipient):
                return web.json_response({"error": "recipient_format_invalid"}, status=400)

            user_result = await session.execute(
                select(User).where(User.id == user_id).with_for_update()
            )
            user = user_result.scalar_one_or_none()
            if user is None:
                return web.json_response({"error": "account_not_found"}, status=404)
            price = round(float(product.price_somoni), 2)
            balance = round(float(user.wallet_balance_somoni or 0), 2)
            if balance < price:
                return web.json_response({
                    "error": "insufficient_balance", "balance_somoni": balance,
                    "required_somoni": price,
                }, status=402)

            # Debit and order + ledger + idempotency row are committed together.
            user.wallet_balance_somoni = round(balance - price, 2)
            order = Order(
                user_id=user_id, product_id=product.id, ff_player_id=recipient,
                amount_somoni=price, payment_provider="wallet_api",
                status=OrderStatus.PAID,
            )
            session.add(order)
            await session.flush()
            session.add(WalletTransaction(
                user_id=user_id, amount_somoni=-price, kind="api_purchase",
                reference=f"api_purchase:{user_id}:{hashlib.sha256(idem.encode()).hexdigest()}", note=f"order_id:{order.id}",
            ))
            session.add(ApiOrderRequest(
                user_id=user_id, idempotency_key=idem, product_id=product_id,
                recipient=recipient, order_id=order.id,
            ))
            try:
                await session.commit()
            except IntegrityError:
                await session.rollback()
                return web.json_response({"error": "idempotency_conflict_retry_lookup"}, status=409)
            order_id = order.id

    if order_id is None:
        return web.json_response({"error": "order_creation_failed"}, status=500)

    if not existing_order:
        # Kick off the supplier attempt after the atomic wallet/order commit.
        # If the worker fails/restarts, the paid order remains in the admin queue.
        asyncio.create_task(_fulfill_after_response(request.app["telegram_bot"], order_id))

    async with get_session() as session:
        order = await session.get(Order, order_id)
        product = await session.get(Product, order.product_id) if order else None
        status = order.status.name.lower() if order else "unknown"
    return web.json_response({
        "order_id": order_id, "status": status,
        "product": product.display_name if product else None,
        "charged_somoni": round(float(order.amount_somoni), 2) if order else None,
        "recipient": order.ff_player_id if order else None,
        "note": "Order accepted. Delivery status may update asynchronously; query this order in the shop bot or contact support.",
    }, status=202)



async def api_wallet_transactions(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    async with get_session() as session:
        result = await session.execute(
            select(WalletTransaction)
            .where(WalletTransaction.user_id == user_id)
            .order_by(WalletTransaction.created_at.desc())
            .limit(50)
        )
        rows = list(result.scalars().all())
    return web.json_response({"transactions": [{
        "id": row.id, "amount_somoni": round(float(row.amount_somoni), 2),
        "kind": row.kind, "note": row.note,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    } for row in rows]})


async def api_wallet_topups(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    from bot.services.payments import _build_alif_link, _build_dc_link
    async with get_session() as session:
        rows = await session.execute(
            select(WalletTopupRequest)
            .where(WalletTopupRequest.user_id == user_id)
            .order_by(WalletTopupRequest.created_at.desc()).limit(30)
        )
        items = [{
            "request_id": row.id,
            "amount_somoni": round(float(row.amount_somoni), 2),
            "bank": row.bank or "dc",
            "status": row.status,
            "proof_submitted": row.payment_reference == "web_proof_submitted",
            "payment_url": (
                _build_alif_link(float(row.amount_somoni))
                if (row.bank or "dc") == "alif"
                else _build_dc_link(row.id, float(row.amount_somoni))
            ),
            "receiving_card_number": config.receiving_card_number,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        } for row in rows.scalars().all()]
    return web.json_response({"topups": items})


async def api_wallet_topup_create(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    try:
        body = await request.json()
        amount = int(body.get("amount_somoni", 0))
        bank = str(body.get("bank", "dc")).lower()
    except Exception:
        return web.json_response({"error": "invalid_request"}, status=400)
    if amount < 10 or amount > 10000 or bank not in ("dc", "alif"):
        return web.json_response({"error": "invalid_amount_or_bank"}, status=400)
    if bank == "dc" and not config.receiving_card_number:
        return web.json_response({"error": "dc_payment_not_configured"}, status=503)
    if bank == "alif" and not config.alif_dc_receiving_account:
        return web.json_response({"error": "alif_payment_not_configured"}, status=503)

    from bot.services.payments import _build_alif_link, _build_dc_link
    async with get_session() as session:
        user = await session.get(User, user_id)
        if user is None:
            return web.json_response({"error": "account_not_found"}, status=404)
        row = WalletTopupRequest(user_id=user_id, amount_somoni=float(amount), bank=bank, status="pending")
        session.add(row)
        await session.commit()
        await session.refresh(row)
        request_id = row.id

    payment_url = _build_alif_link(float(amount)) if bank == "alif" else _build_dc_link(request_id, float(amount))
    return web.json_response({
        "request_id": request_id,
        "amount_somoni": amount,
        "bank": bank,
        "payment_url": payment_url,
        "receiving_card_number": config.receiving_card_number,
        "instructions": "Пардохтро анҷом деҳ ва расидро дар ҳамин саҳифа фирист. Баланс танҳо баъди санҷиши админ пур мешавад.",
    }, status=201)


async def api_wallet_topup_cancel(request: web.Request) -> web.Response:
    """Allow a customer to cancel only an unsubmitted, pending top-up request."""
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    raw_id = request.match_info.get("request_id", "")
    if not raw_id.isdigit():
        return web.json_response({"error": "invalid_request_id"}, status=400)
    async with get_session() as session:
        locked = await session.execute(
            select(WalletTopupRequest).where(WalletTopupRequest.id == int(raw_id)).with_for_update()
        )
        row = locked.scalar_one_or_none()
        if row is None or row.user_id != user_id:
            return web.json_response({"error": "topup_not_found"}, status=404)
        if row.status != "pending" or row.payment_reference == "web_proof_submitted":
            return web.json_response({"error": "topup_cannot_be_cancelled"}, status=409)
        row.status = "cancelled"
        await session.commit()
    return web.json_response({"ok": True, "request_id": int(raw_id), "status": "cancelled"})


async def api_wallet_topup_proof(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    request_id_raw = request.match_info.get("request_id", "")
    if not request_id_raw.isdigit():
        return web.json_response({"error": "invalid_request_id"}, status=400)

    try:
        form = await request.post()
        upload = form.get("receipt")
        if upload is None or not hasattr(upload, "file"):
            return web.json_response({"error": "receipt_required"}, status=400)
        content = upload.file.read(8 * 1024 * 1024 + 1)
        if len(content) > 8 * 1024 * 1024:
            return web.json_response({"error": "receipt_too_large"}, status=413)
        mime = (upload.content_type or "").lower()
        if mime not in ("image/jpeg", "image/png", "image/webp", "application/pdf"):
            return web.json_response({"error": "unsupported_receipt_type"}, status=415)
        filename = (upload.filename or "receipt").replace("/", "_").replace("\\", "_")[:100]
    except Exception:
        return web.json_response({"error": "invalid_multipart_upload"}, status=400)

    from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup
    from bot.config import config
    targets = list(config.admin_user_ids)
    if config.admin_chat_id and config.admin_chat_id not in targets:
        targets.append(config.admin_chat_id)
    if not targets:
        return web.json_response({"error": "admins_not_configured"}, status=503)

    async with get_session() as session:
        locked = await session.execute(
            select(WalletTopupRequest)
            .where(WalletTopupRequest.id == int(request_id_raw))
            .with_for_update()
        )
        topup = locked.scalar_one_or_none()
        if topup is None or topup.user_id != user_id or topup.status != "pending":
            return web.json_response({"error": "topup_not_found_or_closed"}, status=404)
        if topup.payment_reference == "web_proof_submitted":
            return web.json_response({"error": "receipt_already_submitted"}, status=409)
        topup.payment_reference = "web_proof_submitted"
        amount = float(topup.amount_somoni)
        await session.commit()

    async with get_session() as session:
        user = await session.get(User, user_id)
        display_name = user.full_name if user and user.full_name else "Мизоҷ"
        username = user.username if user and user.username else "—"
    caption = (
        f"🧾 <b>Чеки пуркунии баланс #{request_id_raw}</b>\n"
        f"💰 Маблағ: {amount:.2f} сомонӣ\n"
        f"👤 Корбар: {html.escape(display_name)} (@{html.escape(username)})\n"
        f"🆔 User ID: <code>{user_id}</code>\n"
        "🌐 Манбаъ: сомонаи TAJ DONATOR\n\n"
        "❗️ Пеш аз тасдиқ, ворид шудани маблағро дар ҳисоби бонкӣ мустақилона санҷед."
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Тасдиқ ва пур кардани баланс", callback_data=f"wallet:approve:{request_id_raw}"),
        InlineKeyboardButton(text="❌ Рад", callback_data=f"wallet:reject:{request_id_raw}"),
    ]])
    from aiogram.types import BufferedInputFile
    delivered = False
    for target in targets:
        try:
            # Create a fresh upload object for every recipient; Telegram consumes the stream.
            file = BufferedInputFile(content, filename=filename)
            if mime.startswith("image/"):
                await request.app["telegram_bot"].send_photo(
                    target, file, caption=caption, reply_markup=keyboard
                )
            else:
                await request.app["telegram_bot"].send_document(
                    target, file, caption=caption, reply_markup=keyboard
                )
            delivered = True
        except Exception:
            log.exception("Could not forward website top-up receipt #%s to admin %s", request_id_raw, target)
    if not delivered:
        async with get_session() as session:
            row = await session.get(WalletTopupRequest, int(request_id_raw))
            if row and row.user_id == user_id and row.status == "pending" and row.payment_reference == "web_proof_submitted":
                row.payment_reference = None
                await session.commit()
        return web.json_response({"error": "could_not_forward_receipt_to_admin"}, status=503)
    return web.json_response({"ok": True, "request_id": int(request_id_raw), "status": "pending_review"})


async def api_orders(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    async with get_session() as session:
        result = await session.execute(
            select(Order).where(Order.user_id == user_id).order_by(Order.created_at.desc()).limit(50)
        )
        orders = list(result.scalars().all())
        items = []
        for order in orders:
            product = await session.get(Product, order.product_id)
            items.append({
                "order_id": order.id,
                "product": product.display_name if product else "Маҳсулот",
                "recipient": order.ff_player_id,
                "amount_somoni": round(float(order.amount_somoni), 2),
                "status": order.status.value,
                "created_at": order.created_at.isoformat() if order.created_at else None,
            })
    return web.json_response({"orders": items})


async def api_order_status(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    raw_id = request.match_info.get("order_id", "")
    if not raw_id.isdigit():
        return web.json_response({"error": "invalid_order_id"}, status=400)
    async with get_session() as session:
        order = await session.get(Order, int(raw_id))
        if order is None or order.user_id != user_id:
            return web.json_response({"error": "order_not_found"}, status=404)
        return web.json_response({
            "order_id": order.id, "status": order.status.name.lower(),
            "amount_somoni": round(order.amount_somoni, 2),
            "recipient": order.ff_player_id,
        })



async def api_profile_update(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    try:
        body = await request.json()
        name = str(body.get("name", "")).strip()
    except Exception:
        return web.json_response({"error": "invalid_request"}, status=400)
    if not name or len(name) > 32:
        return web.json_response({"error": "invalid_name"}, status=400)
    async with get_session() as session:
        user = await session.get(User, user_id)
        if user is None:
            return web.json_response({"error": "account_not_found"}, status=404)
        user.full_name = name
        await session.commit()
    return web.json_response({"ok": True, "name": name})


async def api_support_ticket(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    try:
        body = await request.json()
        name = str(body.get("name", "")).strip()[:64]
        message = str(body.get("message", "")).strip()
    except Exception:
        return web.json_response({"error": "invalid_request"}, status=400)
    if len(message) < 8 or len(message) > 2000:
        return web.json_response({"error": "invalid_message"}, status=400)
    targets = list(config.admin_user_ids)
    if config.admin_chat_id and config.admin_chat_id not in targets:
        targets.append(config.admin_chat_id)
    if not targets:
        return web.json_response({"error": "admins_not_configured"}, status=503)
    async with get_session() as session:
        user = await session.get(User, user_id)
        username = user.username if user and user.username else "—"
    text = (
        "📩 <b>Паёми нав аз сомонаи TAJ DONATOR</b>\n"
        f"👤 {html.escape(name or 'Мизоҷ')} (@{html.escape(username)})\n"
        f"🆔 <code>{user_id}</code>\n\n{html.escape(message)}"
    )
    delivered = False
    for target in targets:
        try:
            await request.app["telegram_bot"].send_message(target, text, parse_mode="HTML")
            delivered = True
        except Exception:
            log.exception("Could not forward website support ticket for user %s", user_id)
    if not delivered:
        return web.json_response({"error": "support_delivery_failed"}, status=503)
    return web.json_response({"ok": True}, status=202)



async def api_ff_settings_get(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    async with get_session() as session:
        row = await session.get(FFDeviceSettings, user_id)
        if row is None:
            return web.json_response({"settings": None})
        return web.json_response({"settings": {
            "device_model": row.device_model, "ram_gb": row.ram_gb,
            "storage_gb": row.storage_gb, "refresh_rate_hz": row.refresh_rate_hz,
            "graphics": row.graphics, "frame_rate": row.frame_rate,
            "battery_mode": row.battery_mode,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }})


async def api_ff_settings_save(request: web.Request) -> web.Response:
    user_id = await _authenticate(request)
    if user_id is None:
        return web.json_response({"error": "unauthorized"}, status=401)
    try:
        body = await request.json()
        model = str(body.get("device_model", "")).strip()
        ram = body.get("ram_gb")
        storage = body.get("storage_gb")
        hz = body.get("refresh_rate_hz")
        graphics = str(body.get("graphics", "smooth"))
        frame_rate = str(body.get("frame_rate", "high"))
        battery = str(body.get("battery_mode", "balanced"))
        ram = int(ram) if ram not in (None, "") else None
        storage = int(storage) if storage not in (None, "") else None
        hz = int(hz) if hz not in (None, "") else None
    except (TypeError, ValueError):
        return web.json_response({"error": "invalid_settings"}, status=400)
    if len(model) > 100 or (ram is not None and not 1 <= ram <= 64) or (storage is not None and not 8 <= storage <= 4096) or (hz is not None and not 30 <= hz <= 240):
        return web.json_response({"error": "invalid_device_specs"}, status=400)
    if graphics not in ("smooth", "standard", "high") or frame_rate not in ("normal", "high", "ultra") or battery not in ("performance", "balanced", "saving"):
        return web.json_response({"error": "invalid_preference"}, status=400)
    async with get_session() as session:
        row = await session.get(FFDeviceSettings, user_id)
        if row is None:
            row = FFDeviceSettings(user_id=user_id)
            session.add(row)
        row.device_model = model
        row.ram_gb = ram
        row.storage_gb = storage
        row.refresh_rate_hz = hz
        row.graphics = graphics
        row.frame_rate = frame_rate
        row.battery_mode = battery
        await session.commit()
        await session.refresh(row)
        updated_at = row.updated_at.isoformat() if row.updated_at else None
    return web.json_response({"ok": True, "updated_at": updated_at})


def register_wallet_api(app: web.Application, bot, verification_bot=None) -> None:
    app["telegram_bot"] = bot
    app["verification_bot"] = verification_bot
    app.router.add_post("/api/v1/admin/session", api_admin_session_from_customer)
    app.router.add_post("/api/v1/admin/login", api_admin_login)
    app.router.add_post("/api/v1/admin/logout", api_admin_logout)
    app.router.add_get("/api/v1/admin/overview", api_admin_overview)
    app.router.add_post("/api/v1/admin/topups/{request_id}", api_admin_topup_action)
    app.router.add_patch("/api/v1/admin/products/{product_id}", api_admin_product_update)
    app.router.add_post("/api/v1/auth/registration/start", api_registration_start)
    app.router.add_post("/api/v1/auth/registration/verify", api_registration_verify)
    app.router.add_post("/api/v1/auth/telegram", api_telegram_login)
    app.router.add_post("/api/v1/auth/logout", api_logout)
    app.router.add_get("/api/v1/me", api_me)
    app.router.add_get("/api/v1/me/ff-settings", api_ff_settings_get)
    app.router.add_put("/api/v1/me/ff-settings", api_ff_settings_save)
    app.router.add_put("/api/v1/profile", api_profile_update)
    app.router.add_get("/api/v1/wallet/transactions", api_wallet_transactions)
    app.router.add_get("/api/v1/me/avatar", api_me_avatar)
    app.router.add_get("/api/v1/wallet/topups", api_wallet_topups)
    app.router.add_post("/api/v1/wallet/topups", api_wallet_topup_create)
    app.router.add_post("/api/v1/wallet/topups/{request_id}/cancel", api_wallet_topup_cancel)
    app.router.add_post("/api/v1/wallet/topups/{request_id}/proof", api_wallet_topup_proof)
    app.router.add_post("/api/v1/player/validate", api_validate_player)
    app.router.add_get("/api/v1/products", api_products)
    app.router.add_post("/api/v1/orders", api_create_order)
    app.router.add_get("/api/v1/orders", api_orders)
    app.router.add_get("/api/v1/orders/{order_id}", api_order_status)
