import asyncio
import re
import json
import html
import math
from uuid import uuid4

from sqlalchemy import delete, func, select

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.config import config
from bot.db.models import Base, BonusRaffleDraw, BotSetting, Order, OrderStatus, Product, ProductCategory, User, WalletTransaction
from bot.db.repo import (
    adjust_fazercards_balance,
    contest_leaderboard,
    count_proofs_submitted,
    create_contest,
    get_active_contest,
    get_fazercards_balance,
    get_order,
    get_orders_by_group,
    get_product,
    create_order,
    upsert_user,
    get_setting,
    get_user,
    has_referral_with_purchase,
    list_active_products,
    list_all_user_ids,
    list_orders_by_status,
    list_proofs_submitted,
    round_all_product_prices,
    set_fazercards_balance,
    set_order_status,
    set_product_bonus,
    set_product_fzr_mapping,
    set_product_name,
    set_product_telegram_kind,
    set_product_price,
    set_setting,
)
from bot.db.session import get_session
from bot.formatting import format_price
from bot.keyboards import admin_order_keyboard
from bot.services.fulfillment import clear_awaiting_review, confirm_and_deliver, mark_delivered_and_notify
from bot.services.adsgram import get_ad_stats

router = Router(name="admin")


@router.message(Command("specialadd"))
async def special_price_add(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not re.fullmatch(r"@?[A-Za-z0-9_]{5,32}", parts[1]):
        await message.answer("Истифода: /specialadd @username")
        return
    username = parts[1].lstrip("@").casefold()
    async with get_session() as session:
        raw = await get_setting(session, "special_price_usernames", "[]")
        try:
            names = set(json.loads(raw or "[]"))
        except (TypeError, ValueError):
            names = set()
        names.add(username)
        await set_setting(session, "special_price_usernames", json.dumps(sorted(names)))
    await message.answer(f"✅ @{username} ба рӯйхати нархҳои махсус илова шуд.")


@router.message(Command("specialremove"))
async def special_price_remove(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not re.fullmatch(r"@?[A-Za-z0-9_]{5,32}", parts[1]):
        await message.answer("Истифода: /specialremove @username")
        return
    username = parts[1].lstrip("@").casefold()
    async with get_session() as session:
        raw = await get_setting(session, "special_price_usernames", "[]")
        try:
            names = set(json.loads(raw or "[]"))
        except (TypeError, ValueError):
            names = set()
        existed = username in names
        names.discard(username)
        await set_setting(session, "special_price_usernames", json.dumps(sorted(names)))
    await message.answer(
        f"✅ @{username} аз рӯйхати махсус хориҷ шуд." if existed
        else f"ℹ️ @{username} дар рӯйхат набуд."
    )


@router.message(Command("speciallist"))
async def special_price_list(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    async with get_session() as session:
        raw = await get_setting(session, "special_price_usernames", "[]")
    try:
        names = sorted(set(json.loads(raw or "[]")))
    except (TypeError, ValueError):
        names = []
    if not names:
        await message.answer("📋 Рӯйхати нархҳои махсус ҳоло холӣ аст.")
        return
    await message.answer("📋 <b>Истифодабарандагони нархи махсус:</b>\n" +
                         "\n".join(f"• @{name}" for name in names))


@router.message(Command("raffle_pending"))
async def raffle_pending_command(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return
    async with get_session() as session:
        draws = list((await session.scalars(
            select(BonusRaffleDraw)
            .where(BonusRaffleDraw.prize_delivered.is_(False))
            .order_by(BonusRaffleDraw.round_number)
        )).all())
    if not draws:
        await message.answer("Ҳоло ягон ваучери қуръакашӣ барои супоридан намондааст.")
        return
    lines = ["🎁 <b>Ваучерҳои ҳанӯз насупоридашуда</b>"]
    for draw in draws:
        lines.append(
            f"Давр #{draw.round_number} — ғолиб ID <code>{draw.winner_user_id}</code> "
            f"— фармоиш #{draw.winner_order_id} — {draw.prize_name}"
        )
    lines.append("\nПас аз супоридани ваучер: /raffle_awarded <code>рақами_давр</code>")
    await message.answer("\n".join(lines))


@router.message(Command("raffle_awarded"))
async def raffle_awarded_command(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Истифода: /raffle_awarded <code>рақами_давр</code>\nМисол: /raffle_awarded 1")
        return
    async with get_session() as session:
        draw = await session.scalar(
            select(BonusRaffleDraw).where(BonusRaffleDraw.round_number == int(parts[1]))
        )
        if draw is None:
            await message.answer("Ин даври қуръакашӣ ёфт нашуд.")
            return
        if draw.prize_delivered:
            await message.answer("Ваучери ин давр аллакай ҳамчун супоридашуда қайд шудааст.")
            return
        draw.prize_delivered = True
        await session.commit()
    await message.answer(f"✅ Ваучери даври #{parts[1]} ҳамчун супоридашуда қайд шуд.")


@router.message(Command("myid"))
async def show_telegram_user_id(message: Message) -> None:
    """Show a user their own Telegram ID to configure ADMIN_USER_IDS safely."""
    await message.answer(
        "🆔 <b>Telegram ID-и шумо:</b>\n"
        f"<code>{message.from_user.id}</code>\n\n"
        "⚙️ Барои гирифтани чекҳо дар Render → Environment, "
        "ин рақамро ба <code>ADMIN_USER_IDS</code> гузоред. "
        "Агар якчанд админ бошад, ID-ҳоро бо вергул ҷудо кунед."
    )


def is_admin(user_id: int) -> bool:
    # ADMIN_CHAT_ID is often the owner's private Telegram ID. Accept it as
    # an admin identity too; group chat IDs remain distinct from user IDs.
    return user_id in config.admin_user_ids or (
        config.admin_chat_id > 0 and user_id == config.admin_chat_id
    )


@router.message(Command("admincheck"))
async def admin_delivery_check(message: Message) -> None:
    """Verify that configured admin chats are reachable before live orders."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    targets = list(dict.fromkeys(
        [*config.admin_user_ids, *([config.admin_chat_id] if config.admin_chat_id else [])]
    ))
    if not targets:
        await message.answer(
            "❌ ADMIN_USER_IDS ва ADMIN_CHAT_ID холӣ ҳастанд. "
            "ID-и худро бо /myid гиред ва дар Environment танзим кунед."
        )
        return

    results = []
    for target in targets:
        try:
            await message.bot.send_message(
                target,
                f"✅ Санҷиши пайвастшавии админ муваффақ аст. Ин паёмро барои санҷиши FF MARGEDAR фиристодем. (ID: {target})",
            )
            results.append(f"✅ {target} — паём расид")
        except Exception as exc:
            results.append(f"❌ {target} — {type(exc).__name__}: {str(exc)[:180]}")
            import logging
            logging.exception("Admin delivery check failed for destination %s", target)

    await message.answer(
        "🔎 <b>Санҷиши фиристодани паём ба админ</b>\n\n"
        + "\n".join(results)
        + "\n\nБарои DM, админ бояд ботро аввал кушода /start фиристода бошад."
    )


async def _reject_non_admin(message: Message) -> None:
    await message.answer(
        f"⛔ Шумо ҳамчун админ шинохта нашудед (ID-и шумо: {message.from_user.id}).\n"
        f"Дар Render, дар ADMIN_USER_IDS ҳамин рақамро илова кунед ва хидматро "
        f"аз нав деплой кунед."
    )


async def _add_product(message: Message, category: ProductCategory, usage_example: str) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    reports = []
    for line in _batch_lines(message.text, usage_example):
        # The name can contain spaces ("Ваучери лайт"), so take the last
        # three tokens as amount/price/cost and everything between the
        # command and those as the name, rather than a fixed maxsplit that
        # breaks multi-word names.
        parts = line.split()
        if len(parts) < 5:
            reports.append(f"⚠️ Формат нодуруст: {line}")
            continue

        name = " ".join(parts[1:-3])
        amount, price, cost = parts[-3:]
        try:
            amount_value = int(amount)
            price_value = float(price.replace(",", "."))
            cost_value = float(cost.replace(",", "."))
            if amount_value <= 0 or price_value <= 0 or cost_value < 0:
                raise ValueError
            if not all(map(__import__("math").isfinite, (price_value, cost_value))):
                raise ValueError
            if round(price_value) < cost_value:
                reports.append(f"⚠️ {name}: нархи фурӯш аз нархи харид кам аст. Фармоиш илова нашуд.")
                continue
            product = Product(
                name=name,
                category=category,
                diamonds=amount_value,
                price_somoni=round(price_value),
                cost_somoni=cost_value,
            )
        except ValueError:
            reports.append(f"⚠️ {line}: миқдор бояд мусбат, нархи фурӯш мусбат ва нархи харид 0 ё зиёд бошад.")
            continue

        async with get_session() as session:
            session.add(product)
            await session.commit()
            await session.refresh(product)

        extra = f" ({product.display_name})" if product.name[:1].isdigit() else ""
        reports.append(
            f"✅ #{product.id} {product.name}{extra} ба {format_price(product.price_somoni)} сомонӣ "
            f"(фоида {product.margin_somoni:.2f} сомонӣ)"
        )

    if not reports:
        await message.answer(
            f"Истифода: {usage_example} &lt;ном&gt; &lt;миқдор&gt; &lt;нарх_фурӯш&gt; &lt;нарх_харид&gt;\n"
            f"Мисол: {usage_example} Starter 100 10 8"
        )
        return

    await message.answer("\n".join(reports))


@router.message(Command("addproduct"))
async def add_product(message: Message) -> None:
    await _add_product(message, ProductCategory.DIAMONDS, "/addproduct")


@router.message(Command("addstars"))
async def add_stars(message: Message) -> None:
    await _add_product(message, ProductCategory.TELEGRAM, "/addstars")


@router.message(Command("addbigo"))
async def add_bigo(message: Message) -> None:
    await _add_product(message, ProductCategory.BIGO_LIVE, "/addbigo")


@router.message(Command("addffid"))
async def add_ff_indonesia(message: Message) -> None:
    await _add_product(message, ProductCategory.FF_INDONESIA, "/addffid")


def _admin_products_keyboard(rows: list[list[tuple[str, str]]]):
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, callback_data=data)]
            for row in rows for label, data in row
        ]
    )


@router.message(Command("products"))
async def list_products(message: Message) -> None:
    """Open a structured admin catalog: game -> region -> service -> SKUs."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    markup = _admin_products_keyboard([
        [("🔥 Free Fire", "adminproducts:game:ff")],
        [("✈️ Telegram", "adminproducts:game:telegram")],
        [("📡 Bigo Live", "adminproducts:game:bigo")],
    ])
    await message.answer("🛍 <b>Каталоги маҳсулот</b>\n\nАввал бозиро интихоб кунед:", reply_markup=markup)


@router.callback_query(F.data.startswith("adminproducts:"))
async def admin_products_navigation(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Дастрасӣ танҳо барои админ.", show_alert=True)
        return

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    parts = callback.data.split(":")
    action = parts[1] if len(parts) > 1 else "root"
    title = "🛍 <b>Каталоги маҳсулот</b>"
    rows: list[list[tuple[str, str]]] = []

    if action == "game" and len(parts) == 3:
        game = parts[2]
        if game == "ff":
            title += "\n\n🌍 Минтақаи Free Fire-ро интихоб кунед:"
            rows = [
                [("🌐 СНГ", "adminproducts:region:cis")],
                [("🇮🇩 Индонезия", "adminproducts:region:id")],
            ]
        elif game == "telegram":
            title += "\n\n✈️ Хизматрасонии Telegram-ро интихоб кунед:"
            rows = [
                [("⭐ Stars", "adminproducts:section:telegram:stars")],
                [("💎 Premium", "adminproducts:section:telegram:premium")],
            ]
        elif game == "bigo":
            async with get_session() as session:
                products = await list_active_products(session, category=ProductCategory.BIGO_LIVE)
            await _send_admin_product_list(callback, products, "📡 Bigo Live")
            return
        else:
            await callback.answer("Бозӣ ёфт нашуд.", show_alert=True)
            return

    elif action == "region" and len(parts) == 3:
        region = parts[2]
        if region not in {"cis", "id"}:
            await callback.answer("Минтақа ёфт нашуд.", show_alert=True)
            return
        title += "\n\n📦 Хизматрасониро интихоб кунед:"
        rows = [
            [("💎 Алмазҳо ва 🎟 Ваучерҳо", f"adminproducts:section:{region}:diamonds_vouchers")],
            [("🎁 Level Up", f"adminproducts:section:{region}:levelup")],
        ]

    elif action == "section" and len(parts) == 4:
        scope, service = parts[2], parts[3]
        async with get_session() as session:
            if scope == "telegram":
                kind = service if service in {"stars", "premium"} else None
                products = await list_active_products(session, category=ProductCategory.TELEGRAM, telegram_kind=kind)
                label = "Telegram Stars" if kind == "stars" else "Telegram Premium"
            elif scope in {"cis", "id"}:
                category = ProductCategory.DIAMONDS if scope == "cis" else ProductCategory.FF_INDONESIA
                products = await list_active_products(session, category=category)
                if service == "levelup":
                    products = [p for p in products if "level up" in p.name.lower()]
                    label = f"Free Fire {'СНГ' if scope == 'cis' else 'Индонезия'} · Level Up"
                elif service == "diamonds_vouchers":
                    products = [p for p in products if "level up" not in p.name.lower()]
                    label = f"Free Fire {'СНГ' if scope == 'cis' else 'Индонезия'} · Алмазҳо ва Ваучерҳо"
                else:
                    await callback.answer("Хизматрасонӣ ёфт нашуд.", show_alert=True)
                    return
            else:
                await callback.answer("Бахш ёфт нашуд.", show_alert=True)
                return
        await _send_admin_product_list(callback, products, label)
        return
    else:
        title += "\n\nБозиро интихоб кунед:"
        rows = [
            [("🔥 Free Fire", "adminproducts:game:ff")],
            [("✈️ Telegram", "adminproducts:game:telegram")],
            [("📡 Bigo Live", "adminproducts:game:bigo")],
        ]

    rows.append([("🏠 Менюи каталог", "adminproducts:root")])
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, callback_data=data) for label, data in row]
            for row in rows
        ]
    )
    await callback.message.edit_text(title, reply_markup=markup)
    await callback.answer()


async def _send_admin_product_list(callback: CallbackQuery, products: list[Product], label: str) -> None:
    if not products:
        await callback.message.edit_text(
            f"📦 <b>{label}</b>\n\nҲоло дар ин бахш маҳсулоти фаъол нест.",
            reply_markup=_admin_products_keyboard([
                [("⬅️ Ба менюи каталог", "adminproducts:root")]
            ]),
        )
        await callback.answer()
        return

    lines = [f"📦 <b>{label}</b>", ""]
    for product in products:
        lines.append(
            f"#{product.id} · {product.display_name}\n"
            f"💰 Фурӯш: {format_price(product.price_somoni)} сомонӣ"
            f" | Харид: {product.cost_somoni:.2f}"
            f" | Фоида: {product.margin_somoni:.2f} сомонӣ"
        )
    await callback.message.edit_text(
        "\n\n".join(lines)[:3900],
        reply_markup=_admin_products_keyboard([
            [("⬅️ Ба менюи каталог", "adminproducts:root")]
        ]),
    )
    await callback.answer()


@router.message(Command("roundprices"))
async def round_prices_command(message: Message) -> None:
    """One-off (and repeatable) cleanup: rounds every product's price to
    the nearest whole somoni, e.g. 8.90 -> 9. Product prices are meant to
    always be round numbers going forward (new /addproduct and /setprice
    calls already round automatically) — this is just for rows that were
    set before that rule existed."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    async with get_session() as session:
        changed = await round_all_product_prices(session)

    if not changed:
        await message.answer("✅ Ҳама нархҳо аллакай рақами том ҳастанд — чизе иваз нашуд.")
        return

    lines = [f"✅ {len(changed)} нарх рост карда шуд:"]
    for product, old_price in changed:
        lines.append(f"#{product.id} {product.name}: {old_price:.2f} → {format_price(product.price_somoni)} сомонӣ")
    await message.answer("\n".join(lines)[:4000])


@router.message(Command("delproduct"))
async def delete_product(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    reports = []
    for line in _batch_lines(message.text, "/delproduct"):
        parts = line.split(maxsplit=1)
        if len(parts) != 2 or not parts[1].strip().isdigit():
            reports.append(f"⚠️ Формат нодуруст: {line}")
            continue

        async with get_session() as session:
            product = await get_product(session, int(parts[1].strip()))
            if product is None:
                reports.append(f"⚠️ Маҳсулот #{parts[1].strip()} ёфт нашуд.")
                continue
            product.is_active = False
            await session.commit()

        reports.append(f"✅ Маҳсулот #{product.id} ({product.name}) хомӯш карда шуд.")

    if not reports:
        await message.answer("Истифода: /delproduct &lt;ID&gt;\nID-ро аз /products гиред.\n(метавонед якчанд сатрро дар як паём фиристед)")
        return

    await message.answer("\n".join(reports))


@router.message(Command("pending"))
async def pending_orders(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    async with get_session() as session:
        awaiting = await list_orders_by_status(session, OrderStatus.AWAITING_PAYMENT)
        paid = await list_orders_by_status(session, OrderStatus.PAID)

    if not awaiting and not paid:
        await message.answer("Фармоиши боқимонда нест.")
        return

    lines = ["⏳ Дар интизори пардохт:"]
    lines += [f"#{o.id} — {o.amount_somoni:.2f}с — recipient {o.ff_player_id}" for o in awaiting] or ["(нест)"]
    lines.append("\n💰 Пардохт шуда, дар интизори ирсол:")
    lines += [f"#{o.id} — {o.amount_somoni:.2f}с — recipient {o.ff_player_id}" for o in paid] or ["(нест)"]
    await message.answer("\n".join(lines))


@router.message(Command("order"))
async def order_details(message: Message) -> None:
    """Full detail view for one order by ID — what got ordered, by whom,
    for how much, how they said they'd pay, and its current state. Added
    after an admin couldn't tell what a customer's #90 payment screenshot
    was even for from the notification alone."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    parts = message.text.split()
    if len(parts) != 2 or not parts[1].lstrip("#").isdigit():
        await message.answer("Истифода: /order &lt;order_id&gt;\nМисол: /order 90")
        return

    order_id = int(parts[1].lstrip("#"))
    async with get_session() as session:
        order = await get_order(session, order_id)
        if order is None:
            await message.answer(f"⚠️ Фармоиши #{order_id} ёфт нашуд.")
            return
        product = await get_product(session, order.product_id)
        buyer = await get_user(session, order.user_id)
        group = await get_orders_by_group(session, order.cart_group_id) if order.cart_group_id else [order]

    from bot.keyboards import BANK_HINT_NAMES

    if order.bank_hint:
        method = BANK_HINT_NAMES.get(order.bank_hint, order.bank_hint)
    elif order.payment_provider == "referral_balance":
        method = "Баланси реферал"
    else:
        method = "Дастӣ"

    buyer_name = f"@{buyer.username}" if buyer and buyer.username else (buyer.full_name if buyer else None) or "—"
    fzr = (
        f"{product.fzr_category_id}/{product.fzr_offer_id}"
        if product.fzr_category_id and product.fzr_offer_id
        else "(нест — таҳвили дастӣ)"
    )

    lines = [
        f"📦 <b>Фармоиши #{order.id}</b>",
        f"Маҳсулот: {product.display_name}",
        f"ID/username-и қабулкунанда: {order.ff_player_id}",
        f"Мизоҷ: {buyer_name} (id={order.user_id})",
        f"Маблағ: {format_price(order.amount_somoni)} сомонӣ",
        f"Усули пардохт: {method}",
        f"Ҳолат: {order.status.value}",
        f"FazerCards mapping: {fzr}",
        f"Сохта шуд: {order.created_at.strftime('%d.%m.%Y %H:%M')}",
        f"Навсозӣ шуд: {order.updated_at.strftime('%d.%m.%Y %H:%M')}",
    ]
    if order.payment_reference:
        lines.append(f"Payment reference: {order.payment_reference}")
    if order.admin_note:
        lines.append(f"Ёддошт: {order.admin_note}")
    if len(group) > 1:
        others = "\n".join(f"  #{o.id} — {o.ff_player_id}" for o in group if o.id != order.id)
        lines.append(f"Қисми фармоиши гурӯҳӣ (боқимонда):\n{others}")

    await message.answer("\n".join(lines))


@router.message(Command("proofs"))
async def proofs_submitted(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    async with get_session() as session:
        total = await count_proofs_submitted(session)
        rows = await list_proofs_submitted(session, limit=30)

    if not rows:
        await message.answer("То ҳол ягон мизоҷ чек (расиди пардохт) нафиристодааст.")
        return

    lines = [f"🧾 Ҳамагӣ {total} чек фиристода шудааст. Охирин {len(rows)}-то:\n"]
    for order, user in rows:
        name = f"@{user.username}" if user.username else (user.full_name or f"ID{user.id}")
        if order.proof_submitted_at:
            when = order.proof_submitted_at.strftime("%d.%m.%Y %H:%M")
        else:
            # Sent before /proofs tracking existed — created_at is the
            # closest thing we have, not the exact submit time.
            when = order.created_at.strftime("%d.%m.%Y %H:%M") + " (тахминӣ)"
        lines.append(
            f"#{order.id} — {name} (id={user.id}) — {order.amount_somoni:.2f}с — {order.status.value} — {when}"
        )
    await message.answer("\n".join(lines)[:4000])


@router.message(Command("contest_start"))
async def contest_start(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    # Name can have spaces ("Ваучери лайт"), same trailing-args trick as
    # /addproduct: last two tokens are target_referrals/duration_days,
    # everything between the command and those is the prize name.
    parts = message.text.split()
    if len(parts) < 4:
        await message.answer(
            "Истифода: /contest_start &lt;номи ҷоиза&gt; &lt;шумораи реферал&gt; &lt;рӯз&gt;\n"
            "Мисол: /contest_start Ваучери лайт 5 2"
        )
        return

    prize_name = " ".join(parts[1:-2])
    target_str, days_str = parts[-2:]
    try:
        target_referrals = int(target_str)
        duration_days = float(days_str.replace(",", "."))
        if target_referrals <= 0 or duration_days <= 0 or not __import__("math").isfinite(duration_days):
            raise ValueError
    except ValueError:
        await message.answer(
            "⚠️ Маълумот нодуруст аст. Шумораи реферал ва давомнокии озмун бояд аз 0 зиёд бошанд.\n"
            "📝 Мисол: /contest_start Ваучери лайт 5 2"
        )
        return

    async with get_session() as session:
        contest = await create_contest(session, prize_name, target_referrals, duration_days)

    await message.answer(
        f"🏁 Мусобиқа сар шуд!\n\n"
        f"🎁 Ҷоиза: {contest.prize_name}\n"
        f"🎯 Ҳадаф: аввалин каси {contest.target_referrals} дӯсти НАВ даъват кунад ва ҳадди ақал 1-тои онҳо харид кунад\n"
        f"⏰ Анҷом: {contest.ends_at.strftime('%d.%m.%Y %H:%M')} (то {duration_days:g} рӯз)\n\n"
        f"Танҳо касоне ҳисоб мешаванд, ки БАЪД аз ҳозир тавассути линки реферал ба бот ворид шаванд. "
        f"Ғолиб худкор муайян ва огоҳ карда мешавад."
    )


@router.message(Command("contest_status"))
async def contest_status(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    async with get_session() as session:
        contest = await get_active_contest(session)
        if contest is None:
            await message.answer("Ҳозир ягон мусобиқаи фаъол нест. /contest_start истифода баред.")
            return
        rows = await contest_leaderboard(session, contest)
        purchase_flags = {
            user.id: await has_referral_with_purchase(session, user.id, contest.started_at)
            for user, _ in rows
        }

    lines = [
        f"🏁 Мусобиқаи фаъол: {contest.prize_name}",
        f"🎯 Ҳадаф: {contest.target_referrals} реферал (ҳадди ақал 1 харид) | ⏰ Анҷом: {contest.ends_at.strftime('%d.%m.%Y %H:%M')}\n",
    ]
    if not rows:
        lines.append("Ҳанӯз ҳеҷ кас дӯст даъват накардааст.")
    else:
        medals = ["🥇", "🥈", "🥉"]
        for i, (user, count) in enumerate(rows):
            icon = medals[i] if i < 3 else f"{i + 1}."
            name = f"@{user.username}" if user.username else (user.full_name or f"ID{user.id}")
            left = max(contest.target_referrals - count, 0)
            bought = "✅ харид кард" if purchase_flags.get(user.id) else "❌ ҳанӯз харид накард"
            lines.append(f"{icon} {name} — {count}/{contest.target_referrals} (боқӣ {left}) — {bought}")
    await message.answer("\n".join(lines))


@router.message(Command("resetbot"))
async def reset_bot_data_command(message: Message) -> None:
    """Reset customer/order activity while preserving products and bot settings.
    Requires an explicit confirmation argument to avoid accidental data loss."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or parts[1].strip().upper() != "CONFIRM":
        await message.answer(
            "⚠️ Ин фармон маълумоти корбарон, фармоишҳо, ҳамёнҳо, чекҳо ва омори вобастаро тоза мекунад.\n"
            "Маҳсулот, нархҳо ва танзимоти бот нигоҳ дошта мешаванд.\n\n"
            "Пеш аз иҷро backup гиред. Барои тасдиқ нависед:\n"
            "/resetbot CONFIRM"
        )
        return

    # Delete rows in reverse FK order. Keep the product catalog and runtime
    # settings, so prices, supplier mappings and payment/admin settings survive.
    preserved_tables = {Product.__table__.name, BotSetting.__table__.name}
    deleted_counts: dict[str, int] = {}
    async with get_session() as session:
        for table in reversed(Base.metadata.sorted_tables):
            if table.name in preserved_tables:
                continue
            result = await session.execute(delete(table))
            deleted_counts[table.name] = max(result.rowcount or 0, 0)
        await session.commit()

    total_deleted = sum(deleted_counts.values())
    await message.answer(
        "✅ Маълумоти кӯҳна тоза шуд. Бот аз сифр оғоз мекунад.\n\n"
        f"🧹 Сабтҳои тозашуда: {total_deleted}\n"
        "💎 Маҳсулот ва нархҳо: нигоҳ дошта шуданд\n"
        "⚙️ Танзимоти бот: нигоҳ дошта шуданд\n\n"
        "Корбарон ҳангоми /start аз нав сабт мешаванд."
    )



# ---------------------------------------------------------------------------
# Customer wallet administration. These commands modify the CUSTOMER wallet,
# not the supplier/FazerCards balance handled by /balance and /setbalance.
# ---------------------------------------------------------------------------

@router.message(Command("walletusers"))
async def wallet_users_command(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    parts = (message.text or "").split()
    page = 1
    if len(parts) > 1:
        if not parts[1].isdigit() or int(parts[1]) < 1:
            await message.answer("Истифода: /walletusers [саҳифа]\nМисол: /walletusers 1")
            return
        page = int(parts[1])
    page_size = 15
    async with get_session() as session:
        total = int((await session.execute(select(func.count()).select_from(User))).scalar_one())
        users = list((await session.execute(
            select(User).order_by(User.created_at.desc(), User.id.desc())
            .offset((page - 1) * page_size).limit(page_size)
        )).scalars().all())
    pages = max(1, (total + page_size - 1) // page_size)
    if page > pages:
        await message.answer(f"Ин саҳифа вуҷуд надорад. Саҳифаҳо: 1–{pages}")
        return
    if not users:
        await message.answer("Ҳоло корбаре дар база нест.")
        return
    lines = [f"👥 <b>Корбарон ва балансҳо</b> — {page}/{pages}", f"Ҳамагӣ: {total}\n"]
    for user in users:
        name = html.escape(user.full_name or "Бе ном")
        username = f"@{html.escape(user.username)}" if user.username else "бе username"
        lines.append(
            f"• <b>{name}</b> ({username})\n"
            f"  ID: <code>{user.id}</code> | Баланс: <b>{float(user.wallet_balance_somoni or 0):.2f} сомонӣ</b>"
        )
    lines.append(f"\nСаҳифаи дигар: /walletusers {page + 1}" if page < pages else "\nОхирин саҳифа.")
    lines.append("Барои тафсилот: /userwallet TELEGRAM_ID")
    await message.answer("\n".join(lines))


@router.message(Command("userwallet"))
async def user_wallet_details_command(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Истифода: /userwallet TELEGRAM_ID")
        return
    target_id = int(parts[1])
    async with get_session() as session:
        user = await session.get(User, target_id)
        if user is None:
            await message.answer("Корбар дар база ёфт нашуд.")
            return
        transactions = list((await session.execute(
            select(WalletTransaction).where(WalletTransaction.user_id == target_id)
            .order_by(WalletTransaction.created_at.desc(), WalletTransaction.id.desc()).limit(10)
        )).scalars().all())
    name = html.escape(user.full_name or "Бе ном")
    username = f"@{html.escape(user.username)}" if user.username else "бе username"
    lines = [
        "👤 <b>Маълумоти ҳамёни корбар</b>",
        f"Ном: {name}",
        f"Username: {username}",
        f"Telegram ID: <code>{user.id}</code>",
        f"Баланс: <b>{float(user.wallet_balance_somoni or 0):.2f} сомонӣ</b>",
        "\n<b>10 амалиёти охирин:</b>",
    ]
    if transactions:
        for tx in transactions:
            sign = "+" if tx.amount_somoni >= 0 else ""
            note = html.escape(tx.note or tx.kind)
            lines.append(
                f"#{tx.id} | {sign}{tx.amount_somoni:.2f} сомонӣ | "
                f"{tx.created_at.strftime('%d.%m.%Y %H:%M')} | {note}"
            )
    else:
        lines.append("Ҳоло амалиёт нест.")
    lines.append(
        "\nИлова: /walletadd ID SUM\n"
        "Кам кардан: /walletdeduct ID SUM\n"
        "Танзими дақиқ: /walletset ID SUM"
    )
    await message.answer("\n".join(lines))


async def _admin_change_customer_wallet(message: Message, action: str) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    parts = (message.text or "").split()
    usage = {
        "add": "/walletadd TELEGRAM_ID SUM",
        "deduct": "/walletdeduct TELEGRAM_ID SUM",
        "set": "/walletset TELEGRAM_ID SUM",
    }[action]
    if len(parts) != 3 or not parts[1].isdigit():
        await message.answer(f"Истифода: {usage}\nМисол: {usage.split()[0]} 123456789 200")
        return
    target_id = int(parts[1])
    try:
        amount = float(parts[2].replace(",", "."))
        if not math.isfinite(amount) or amount < 0 or (action in ("add", "deduct") and amount <= 0):
            raise ValueError
    except ValueError:
        await message.answer("Маблағ нодуруст аст. Рақами мусбат ворид кунед; барои танзими баланс 0 низ мумкин аст.")
        return

    old_balance = new_balance = 0.0
    username = None
    async with get_session() as session:
        locked = await session.execute(
            select(User).where(User.id == target_id).with_for_update()
        )
        user = locked.scalar_one_or_none()
        if user is None:
            await message.answer("Корбар дар база ёфт нашуд.")
            return
        old_balance = round(float(user.wallet_balance_somoni or 0), 2)
        if action == "add":
            new_balance = round(old_balance + amount, 2)
            delta = amount
            kind = "admin_adjust"
        elif action == "deduct":
            if amount > old_balance:
                await message.answer(
                    f"Баланс кофӣ нест. Баланси ҳозира: {old_balance:.2f} сомонӣ."
                )
                return
            new_balance = round(old_balance - amount, 2)
            delta = -amount
            kind = "admin_deduct"
        else:
            new_balance = round(amount, 2)
            delta = round(new_balance - old_balance, 2)
            kind = "admin_set"
        user.wallet_balance_somoni = new_balance
        username = user.username
        session.add(WalletTransaction(
            user_id=target_id,
            amount_somoni=delta,
            kind=kind,
            reference=f"admin_wallet:{message.from_user.id}:{uuid4().hex}",
            note=f"admin:{message.from_user.id}; old:{old_balance:.2f}; new:{new_balance:.2f}",
        ))
        await session.commit()

    action_text = {"add": "илова шуд", "deduct": "кам карда шуд", "set": "танзим шуд"}[action]
    await message.answer(
        "✅ <b>Баланс тағйир дода шуд</b>\n"
        f"Корбар: {('@' + html.escape(username)) if username else str(target_id)}\n"
        f"ID: <code>{target_id}</code>\n"
        f"Қабл: {old_balance:.2f} сомонӣ\n"
        f"Ҳозир: <b>{new_balance:.2f} сомонӣ</b>\n"
        f"Фарқ: {delta:+.2f} сомонӣ\n"
        f"Амал: {action_text}"
    )
    try:
        await message.bot.send_message(
            target_id,
            "💳 Баланси ҳамёни шумо аз ҷониби маъмур тағйир дода шуд.\n"
            f"Баланс пеш аз тағйир: {old_balance:.2f} сомонӣ\n"
            f"Баланс ҳозир: {new_balance:.2f} сомонӣ",
        )
    except Exception:
        pass


@router.message(Command("walletadd"))
async def wallet_add_command(message: Message) -> None:
    await _admin_change_customer_wallet(message, "add")


@router.message(Command("walletdeduct"))
async def wallet_deduct_command(message: Message) -> None:
    await _admin_change_customer_wallet(message, "deduct")


@router.message(Command("walletset"))
async def wallet_set_command(message: Message) -> None:
    await _admin_change_customer_wallet(message, "set")


@router.message(Command("userstats"))
async def user_stats_command(message: Message) -> None:
    """Show database-backed user counts so the owner can diagnose apparent count mismatches."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    async with get_session() as session:
        total_result = await session.execute(select(func.count()).select_from(User))
        accepted_result = await session.execute(
            select(func.count()).select_from(User).where(User.accepted_terms_at.is_not(None))
        )
        total = int(total_result.scalar_one())
        accepted = int(accepted_result.scalar_one())
        latest_result = await session.execute(select(func.max(User.created_at)))
        latest = latest_result.scalar_one()
    latest_text = latest.strftime("%d.%m.%Y %H:%M") if latest else "—"
    await message.answer(
        "📊 <b>Омори воқеии базаи ҳамин бот</b>\n\n"
        f"👥 Сабтшуда дар база: <b>{total}</b>\n"
        f"✅ Шартномаро қабул кардаанд: <b>{accepted}</b>\n"
        f"🕒 Охирин сабти нав: <b>{latest_text}</b>\n\n"
        "Эзоҳ: Telegram рӯйхати ҳамаи одамони ботро намедиҳад; ин рақам шумораи сабтҳои база аст. "
        "Агар шумора аз он чизе, ки мебинед, фарқ кунад, DATABASE_URL метавонад ба базаи кӯҳна ё муштарак ишора кунад."
    )


MAINTENANCE_SETTING_KEY = "maintenance_mode"


@router.message(Command("maintenance"))
async def maintenance_command(message: Message) -> None:
    """Blocks NEW payments (see bot/handlers/customer.py's confirm_order /
    pay_with_balance) without touching the bot otherwise — catalog
    browsing still works, existing orders keep processing normally.
    Stored in the database (not an in-memory flag) so it survives a
    Render restart instead of silently flipping back to accepting
    payments the admin meant to keep blocked."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    arg = message.text.split(maxsplit=1)
    arg = arg[1].strip().lower() if len(arg) > 1 else ""

    async with get_session() as session:
        if arg in ("on", "1", "фаъол"):
            await set_setting(session, MAINTENANCE_SETTING_KEY, "1")
            await message.answer(
                "🛠 Ҳолати таъмирот ФАЪОЛ шуд — мизоҷони нав ҳангоми пардохт паёми "
                "таъмиротро мебинанд, фармоиши нав сохта намешавад.\n"
                "Хомӯш кардан: /maintenance off"
            )
        elif arg in ("off", "0", "хомуш", "хомӯш"):
            await set_setting(session, MAINTENANCE_SETTING_KEY, "0")
            await message.answer("✅ Ҳолати таъмирот ХОМӮШ шуд — бот боз пардохти нав қабул мекунад.")
        else:
            current = await get_setting(session, MAINTENANCE_SETTING_KEY, "0")
            state_text = "🛠 ФАЪОЛ (пардохти нав баста аст)" if current == "1" else "✅ хомӯш (пардохт кор мекунад)"
            await message.answer(
                f"Ҳолати ҳозира: {state_text}\n\nИстифода: /maintenance on | off"
            )


@router.message(Command("balance"))
async def balance_command(message: Message) -> None:
    """Shows our own tracked estimate of the admin's FazerCards balance —
    not a live query (no such endpoint has been found/confirmed on
    FazerCards' API), just this bot's running tally: starts from whatever
    /setbalance or /addbalance last set, and auto-decreases by a
    product's cost_somoni every time a real FazerCards delivery succeeds
    (see bot/services/fulfillment.py's _attempt_delivery). Can drift from
    the real number if a top-up happens without /addbalance — resync with
    /setbalance when in doubt."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    async with get_session() as session:
        current = await get_fazercards_balance(session)
    await message.answer(
        f"💰 Баланси тахминии FazerCards: {current:.2f} сомонӣ\n\n"
        f"(Ин тахмини худи бот аст, на пурсиши зинда аз FazerCards — "
        f"баъд аз ҳар пуркунии воқеӣ /addbalance &lt;маблағ&gt;-ро занед, "
        f"ё барои танзими дуруст /setbalance &lt;маблағ&gt;.)"
    )


@router.message(Command("setbalance"))
async def setbalance_command(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Истифода: /setbalance &lt;маблағ дар сомонӣ&gt;\nМасалан: /setbalance 150")
        return
    try:
        amount = float(parts[1].strip().replace(",", "."))
        if not __import__("math").isfinite(amount) or amount < 0:
            raise ValueError
    except ValueError:
        await message.answer("⚠️ Маблағ бояд рақами дурусти 0 ё аз он зиёд бошад. Мисол: /setbalance 150")
        return
    async with get_session() as session:
        new_balance = await set_fazercards_balance(session, amount)
    await message.answer(f"✅ Баланси тахминии FazerCards ба {new_balance:.2f} сомонӣ танзим шуд.")


@router.message(Command("addbalance"))
async def addbalance_command(message: Message) -> None:
    """After a real FazerCards top-up (e.g. the admin sends $20 via their
    site) — adds to the tracked estimate instead of overwriting it, so it
    doesn't lose the running deductions from deliveries that already
    happened since the last /setbalance."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Истифода: /addbalance &lt;маблағ дар сомонӣ&gt;\nМасалан: /addbalance 50")
        return
    try:
        delta = float(parts[1].strip().replace(",", "."))
        if not __import__("math").isfinite(delta) or delta <= 0:
            raise ValueError
    except ValueError:
        await message.answer("⚠️ Маблағи илова бояд рақами мусбат бошад. Мисол: /addbalance 50")
        return
    async with get_session() as session:
        new_balance = await adjust_fazercards_balance(session, delta)
    await message.answer(f"✅ {delta:+.2f} сомонӣ илова шуд. Баланси тахминии ҳозира: {new_balance:.2f} сомонӣ.")


@router.message(
    F.text.regexp(r"^/(broadcast|эълон)(@\w+)?(?:\s|$)")
    | F.caption.regexp(r"^/(broadcast|эълон)(@\w+)?(?:\s|$)")
)
async def broadcast(message: Message) -> None:
    """Broadcast text, or a photo with caption, to all registered users.

    Usage:
      /broadcast Матни эълон
      Send a photo with caption: /broadcast Матни эълон
      Reply to a photo with: /broadcast Матни эълон
    """
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    command_text = message.caption or message.text or ""
    photo = message.photo[-1] if message.photo else None
    if photo is None and message.reply_to_message and message.reply_to_message.photo:
        photo = message.reply_to_message.photo[-1]

    parts = command_text.split(maxsplit=1)
    if len(parts) != 2 or not parts[1].strip():
        await message.answer(
            "Истифода:\n"
            "• /broadcast &lt;матн&gt;\n"
            "• Сурат фиристед ва дар caption нависед: /broadcast &lt;матн&gt;\n"
            "• Ё ба сурат reply карда нависед: /broadcast &lt;матн&gt;"
        )
        return

    announcement_text = parts[1].strip()
    if photo is not None and len(announcement_text) > 1024:
        await message.answer("⚠️ Матни эълон бо сурат набояд аз 1024 аломат зиёд бошад.")
        return

    async with get_session() as session:
        user_ids = await list_all_user_ids(session)

    sent = 0
    failed = 0
    for user_id in user_ids:
        try:
            if photo is not None:
                await message.bot.send_photo(
                    chat_id=user_id,
                    photo=photo.file_id,
                    caption=announcement_text,
                    parse_mode=None,
                )
            else:
                await message.bot.send_message(user_id, announcement_text, parse_mode=None)
            sent += 1
        except Exception:
            # Blocked/deactivated users must not stop the remaining broadcast.
            failed += 1
        await asyncio.sleep(0.05)

    media_label = "бо сурату матн" if photo is not None else "бо матн"
    await message.answer(
        f"📢 Эълон {media_label} фиристода шуд: ба {sent} корбар расид"
        + (f", ба {failed} нафар нарасид (эҳтимол ботро баста бошанд)." if failed else ".")
    )


@router.callback_query(F.data.startswith("admin:paid:"))
async def confirm_payment(callback: CallbackQuery, bot: Bot) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Танҳо админ метавонад ин корро кунад.", show_alert=True)
        return

    order_id = int(callback.data.split(":")[2])
    result = await confirm_and_deliver(bot, order_id)
    if result is None:
        await callback.answer("Фармоиш ёфт нашуд.", show_alert=True)
        return

    await callback.message.edit_reply_markup(reply_markup=admin_order_keyboard(result.order))
    if result.auto_delivered:
        await callback.answer("Автоматӣ ирсол шуд.")
    else:
        await callback.answer("Тасдиқ шуд. Лутфан дастӣ ирсол карда, 'Delivered' -ро зер кунед.")


@router.callback_query(F.data.startswith("admin:reject:"))
async def reject_payment(callback: CallbackQuery, bot: Bot) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Танҳо админ метавонад ин корро кунад.", show_alert=True)
        return

    order_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        order = await get_order(session, order_id)
        if order is None:
            await callback.answer("Фармоиш ёфт нашуд.", show_alert=True)
            return
        group = await get_orders_by_group(session, order.cart_group_id) if order.cart_group_id else [order]
        for o in group:
            await set_order_status(session, o, OrderStatus.CANCELLED)

    await callback.message.edit_reply_markup(reply_markup=None)
    await bot.send_message(
        order.user_id,
        f"❌ Фармоиши #{order.id} рад карда шуд. Агар ин хато бошад, бо админ тамос гиред.",
    )
    await clear_awaiting_review(bot, order)
    await callback.answer("Рад карда шуд.")


@router.callback_query(F.data.startswith("admin:delivered:"))
async def mark_delivered(callback: CallbackQuery, bot: Bot) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Танҳо админ метавонад ин корро кунад.", show_alert=True)
        return

    order_id = int(callback.data.split(":")[2])
    order = await mark_delivered_and_notify(bot, order_id)
    if order is None:
        await callback.answer("Фармоиш ёфт нашуд.", show_alert=True)
        return

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Қайд шуд ҳамчун ирсолшуда.")


@router.message(Command("admindonate"))
async def admin_donate_command(message: Message) -> None:
    """Create a complimentary Free Fire diamond order for the admin, without payment/proof review."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    parts = (message.text or "").split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isalnum():
        await message.answer(
            "💎 <b>Донати админӣ</b>\n"
            "Истифода: <code>/admindonate product_id FreeFire_ID</code>\n"
            "Мисол: <code>/admindonate 3 123456789</code>\n"
            "ID-и бастаашро аз фармони /products бинед."
        )
        return

    product_id = int(parts[1])
    player_id = parts[2]
    async with get_session() as session:
        product = await get_product(session, product_id)
        if product is None or not product.is_active:
            await message.answer("⚠️ Ин баста ёфт нашуд ё фаъол нест. /products-ро бинед.")
            return
        if product.category != ProductCategory.DIAMONDS:
            await message.answer("⚠️ Ин фармон танҳо барои бастаҳои Free Fire (СНГ) аст.")
            return
        await upsert_user(
            session, message.from_user.id,
            message.from_user.username,
            message.from_user.full_name,
        )
        order = await create_order(
            session=session,
            user_id=message.from_user.id,
            product=product,
            ff_player_id=player_id,
            payment_provider="admin_complimentary",
            paid_with_referral_balance=False,
        )

    result = await confirm_and_deliver(message.bot, order.id)
    if result is None:
        await message.answer(f"⚠️ Фармоиши админӣ #{order.id} сохта шуд, аммо тасдиқ нашуд.")
        return
    if result.auto_delivered:
        await message.answer(
            f"✅ Донати админӣ бомуваффақият фиристода шуд!\n"
            f"📦 {product.display_name}\n🎮 ID: <code>{player_id}</code>\n"
            f"🧾 Фармоиш: #{order.id}\n💰 Пардохт/чек талаб нашуд."
        )
    else:
        await message.answer(
            f"⚠️ Фармоиши админӣ #{order.id} сохта ва ҳамчун пардохтшуда тасдиқ шуд, "
            "аммо таҳвили худкор анҷом нашуд. Агар дастӣ фиристодӣ, "
            f"<code>/delivered {order.id}</code> зан."
        )


@router.message(Command("paid"))
async def paid_command(message: Message) -> None:
    """For when the admin has verified payment themselves (checked their
    own bank app/balance) and neither the photo-review flow nor the SMS
    auto-confirm caught it — same effect as tapping "✅ Пардохт тасдиқ
    шуд" on the order's original message, just callable directly by order
    number without scrolling back to find it."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    reports = []
    for line in _batch_lines(message.text, "/paid"):
        parts = line.split(maxsplit=1)
        if len(parts) != 2 or not parts[1].strip().isdigit():
            reports.append(f"⚠️ Формат нодуруст: {line}")
            continue

        order_id = int(parts[1].strip())
        async with get_session() as session:
            order = await get_order(session, order_id)
            if order is None:
                reports.append(f"⚠️ Фармоиши #{order_id} ёфт нашуд.")
                continue
            if order.status != OrderStatus.AWAITING_PAYMENT:
                reports.append(
                    f"⚠️ Фармоиши #{order_id} аллакай '{order.status.value}' аст — такрор намекунам."
                )
                continue

        result = await confirm_and_deliver(message.bot, order_id)
        if result is None:
            reports.append(f"⚠️ Фармоиши #{order_id} ёфт нашуд.")
            continue
        status_note = (
            "автоматӣ ирсол шуд" if result.auto_delivered
            else "лутфан дастӣ иҷро карда, 'Delivered' ё /delivered занед"
        )
        reports.append(f"✅ Фармоиши #{order_id} ҳамчун пардохтшуда тасдиқ шуд — {status_note}.")

    if not reports:
        await message.answer(
            "Истифода: /paid &lt;рақами фармоиш&gt;\nМисол: /paid 21\n"
            "(метавонед якчанд сатрро дар як паём фиристед)"
        )
        return

    await message.answer("\n".join(reports))


@router.message(Command("underpaid"))
async def underpaid_command(message: Message) -> None:
    """A customer sent less than the order's price (real observed case:
    order #41 was 15.90с, customer's bank transfer was exactly 15с — the
    SMS webhook correctly refused to auto-confirm a mismatched amount, but
    nobody told the customer why nothing happened next). This tells them
    the exact shortfall and points at cheaper in-stock alternatives.
    Never touches order.status — the order is genuinely still unpaid; the
    customer has to act (top up the difference, or pick something
    cheaper) before anything gets confirmed."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    reports = []
    for line in _batch_lines(message.text, "/underpaid"):
        parts = line.split()
        if len(parts) != 3:
            reports.append(f"⚠️ Формат нодуруст: {line}")
            continue
        if not parts[1].isdigit():
            reports.append(f"⚠️ order_id бояд рақам бошад: {line}")
            continue
        try:
            received = float(parts[2])
        except ValueError:
            reports.append(f"⚠️ Маблағ бояд рақам бошад: {line}")
            continue

        order_id = int(parts[1])
        async with get_session() as session:
            order = await get_order(session, order_id)
            if order is None:
                reports.append(f"⚠️ Фармоиши #{order_id} ёфт нашуд.")
                continue
            if order.status != OrderStatus.AWAITING_PAYMENT:
                reports.append(f"⚠️ Фармоиши #{order_id} аллакай '{order.status.value}' аст.")
                continue
            if received >= order.amount_somoni:
                reports.append(
                    f"⚠️ #{order_id}: {received:.2f}с камтар нест (фармоиш {order.amount_somoni:.2f}с) — норасоӣ надорад."
                )
                continue

            shortfall = order.amount_somoni - received
            product = await get_product(session, order.product_id)
            cheaper = []
            if product is not None:
                candidates = await list_active_products(session, category=product.category)
                cheaper = [p for p in candidates if p.price_somoni <= received and p.id != product.id]

        lines = [
            f"⚠️ Мо {received:.2f} сомонӣ гирифтем, аммо фармоиши шумо #{order_id} {order.amount_somoni:.2f} сомонӣ буд.",
            f"Норасоӣ: {shortfall:.2f} сомонӣ.",
            "",
            f"Лутфан ё боқимондаи {shortfall:.2f} сомониро бо ҳамон корт/усул фиристед,",
        ]
        if cheaper:
            lines.append("ё бастаи арзонтарро интихоб кунед:")
            for p in cheaper[:5]:
                lines.append(f"  • {p.display_name} — {format_price(p.price_somoni)} сомонӣ")
        else:
            lines.append("ё бо админ тамос гиред барои бастаи мувофиқ.")

        try:
            await message.bot.send_message(order.user_id, "\n".join(lines))
        except Exception:
            reports.append(f"⚠️ Фармоиши #{order_id}: ба мизоҷ фиристода нашуд (шояд ботро блок кардааст).")
            continue

        reports.append(f"✅ Фармоиши #{order_id}: мизоҷ огоҳ карда шуд (норасоӣ {shortfall:.2f}с).")

    if not reports:
        await message.answer(
            "Истифода: /underpaid &lt;order_id&gt; &lt;маблағи гирифташуда&gt;\n"
            "Мисол: /underpaid 41 15\n"
            "(метавонед якчанд сатрро дар як паём фиристед)"
        )
        return

    await message.answer("\n".join(reports))


@router.message(Command("underpaidok"))
async def underpaid_ok_command(message: Message) -> None:
    """The opposite of /underpaid: the admin already went ahead and
    fulfilled a short order as a one-time courtesy (already paid/delivered
    by the time this runs — unlike /underpaid, it does NOT check or touch
    order.status) and just wants the customer told not to repeat it. Takes
    the same &lt;order_id&gt; &lt;received_amount&gt; shape as /underpaid so the
    shortfall math is identical either way."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    reports = []
    for line in _batch_lines(message.text, "/underpaidok"):
        parts = line.split()
        if len(parts) != 3:
            reports.append(f"⚠️ Формат нодуруст: {line}")
            continue
        if not parts[1].isdigit():
            reports.append(f"⚠️ order_id бояд рақам бошад: {line}")
            continue
        try:
            received = float(parts[2])
        except ValueError:
            reports.append(f"⚠️ Маблағ бояд рақам бошад: {line}")
            continue

        order_id = int(parts[1])
        async with get_session() as session:
            order = await get_order(session, order_id)
            if order is None:
                reports.append(f"⚠️ Фармоиши #{order_id} ёфт нашуд.")
                continue

        shortfall = order.amount_somoni - received
        if shortfall <= 0:
            text = f"✅ Фармоиши шумо #{order_id} гузаронида шуд! Ташаккур барои харид."
        else:
            text = (
                f"✅ Фармоиши шумо #{order_id} гузаронида шуд — гарчанде ки {shortfall:.2f} сомонӣ "
                f"камтар фиристода будед (бояд {order.amount_somoni:.2f} сомонӣ мебуд, шумо "
                f"{received:.2f} сомонӣ фиристодед). Ин дафъа мо истисно кардем.\n\n"
                f"⚠️ Лутфан дар фармоишҳои оянда маблағи ПУРРАРО фиристед — вагарна фармоиш "
                f"тасдиқ намешавад."
            )

        try:
            await message.bot.send_message(order.user_id, text)
        except Exception:
            reports.append(f"⚠️ Фармоиши #{order_id}: ба мизоҷ фиристода нашуд (шояд ботро блок кардааст).")
            continue

        reports.append(f"✅ Фармоиши #{order_id}: мизоҷ огоҳ карда шуд (гузашт, бо огоҳии оянда).")

    if not reports:
        await message.answer(
            "Истифода: /underpaidok &lt;order_id&gt; &lt;маблағи гирифташуда&gt;\n"
            "Мисол: /underpaidok 41 15\n"
            "(метавонед якчанд сатрро дар як паём фиристед)"
        )
        return

    await message.answer("\n".join(reports))


@router.message(Command("apologize"))
async def apologize_command(message: Message) -> None:
    """For when diamonds/stars genuinely couldn't be delivered because of a
    technical problem (FazerCards down, delayed recheck exhausted, etc.) —
    sends the customer a proper apology instead of leaving the order
    silently hanging. Never touches order.status; purely a customer-facing
    message, same spirit as /underpaid and /underpaidok."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    if len(message.text.split(maxsplit=1)) < 2:
        await message.answer(
            "Истифода: /apologize &lt;order_id&gt; [шарҳи иловагӣ]\n"
            "Мисол: /apologize 41\n"
            "Мисол бо шарҳ: /apologize 41 Фардо пагоҳирӯзӣ ҳал мешавад.\n"
            "(метавонед якчанд сатрро дар як паём фиристед)"
        )
        return

    reports = []
    for line in _batch_lines(message.text, "/apologize"):
        parts = line.split(maxsplit=1)
        if len(parts) < 2:
            reports.append(f"⚠️ Формат нодуруст: {line}")
            continue

        rest = parts[1].split(maxsplit=1)
        if not rest[0].isdigit():
            reports.append(f"⚠️ order_id бояд рақам бошад: {line}")
            continue
        order_id = int(rest[0])
        extra_note = rest[1].strip() if len(rest) > 1 else ""

        async with get_session() as session:
            order = await get_order(session, order_id)
            if order is None:
                reports.append(f"⚠️ Фармоиши #{order_id} ёфт нашуд.")
                continue

        text = (
            f"🙏 Узр мехоҳем! Фармоиши шумо #{order_id} бинобар мушкилии техникӣ "
            f"(аз тарафи система/провайдер, на аз шумо) ҳанӯз пурра иҷро нашудааст.\n\n"
            f"Мо аллакай дар ҳоли ҳалли масъала ҳастем ва фармоишатонро дар наздиктарин "
            f"вақт иҷро мекунем — агар хоҳед, метавонем маблағатонро пурра баргардонем.\n\n"
            f"Барои нороҳатии эҷодшуда узр мехоҳем ва аз сабри шумо ташаккур мегӯем! 🙏"
        )
        if extra_note:
            text += f"\n\n{extra_note}"

        try:
            await message.bot.send_message(order.user_id, text)
        except Exception:
            reports.append(f"⚠️ Фармоиши #{order_id}: ба мизоҷ фиристода нашуд (шояд ботро блок кардааст).")
            continue

        reports.append(f"✅ Фармоиши #{order_id}: узрхоҳӣ ба мизоҷ фиристода шуд.")

    if not reports:
        await message.answer(
            "Истифода: /apologize &lt;order_id&gt; [шарҳи иловагӣ]\n"
            "Мисол: /apologize 41\n"
            "Мисол бо шарҳ: /apologize 41 Фардо пагоҳирӯзӣ ҳал мешавад.\n"
            "(метавонед якчанд сатрро дар як паём фиристед)"
        )
        return

    await message.answer("\n".join(reports))


@router.message(Command("delivered"))
async def delivered_command(message: Message) -> None:
    """For orders delivered by hand outside the normal flow (e.g. FazerCards
    auto-delivery failed, admin fulfilled it manually on the site/app
    directly) — marks the order DELIVERED and triggers the review prompt,
    exactly like tapping the "Delivered" button, without having to scroll
    back to find that original message."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    reports = []
    for line in _batch_lines(message.text, "/delivered"):
        parts = line.split(maxsplit=1)
        if len(parts) != 2 or not parts[1].strip().isdigit():
            reports.append(f"⚠️ Формат нодуруст: {line}")
            continue

        order_id = int(parts[1].strip())
        async with get_session() as session:
            order = await get_order(session, order_id)
            if order is None:
                reports.append(f"⚠️ Фармоиши #{order_id} ёфт нашуд.")
                continue
            if order.status == OrderStatus.DELIVERED:
                reports.append(
                    f"⚠️ Фармоиши #{order_id} аллакай 'ирсолшуда' қайд шудааст — "
                    f"такрор намекунам (то дучандкунии бонуси реферал набошад)."
                )
                continue

        await mark_delivered_and_notify(message.bot, order_id)
        reports.append(f"✅ Фармоиши #{order_id} ирсолшуда қайд шуд, дархости шарҳ ба мизоҷ фиристода шуд.")

    if not reports:
        await message.answer(
            "Истифода: /delivered &lt;рақами фармоиш&gt;\nМисол: /delivered 21\n"
            "(метавонед якчанд сатрро дар як паём фиристед)"
        )
        return

    await message.answer("\n".join(reports))


@router.message(Command("fzr_categories"))
async def fzr_categories(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    from bot.services.fazercards import FazerCardsError, list_topup_categories

    query = message.text.split(maxsplit=1)
    search = query[1].strip().lower() if len(query) > 1 else None

    try:
        data = await list_topup_categories(limit=500)
    except FazerCardsError as exc:
        await message.answer(f"⚠️ Хатои FazerCards: {exc}")
        return

    items = data.get("items", [])
    if search:
        items = [
            i
            for i in items
            if search in (i.get("name") or "").lower() or search in (i.get("category_id") or "").lower()
        ]

    if not items:
        await message.answer("Ягон категория ёфт нашуд. Истифода: /fzr_categories free fire")
        return

    lines = [f"{i['category_id']} — {i.get('name', '?')}" for i in items[:40]]
    suffix = f"\n\n(... ва {len(items) - 40} дигар, ҷустуҷӯро дақиқтар кунед)" if len(items) > 40 else ""
    await message.answer(
        f"Категорияҳо (Total: {data.get('meta', {}).get('total', len(items))}):\n" + "\n".join(lines) + suffix
    )


@router.message(Command("fzr_offers"))
async def fzr_offers(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Истифода: /fzr_offers &lt;category_id&gt;\ncategory_id-ро аз /fzr_categories гиред.")
        return

    from bot.services.fazercards import FazerCardsError, get_topup_offers

    try:
        data = await get_topup_offers(parts[1].strip())
    except FazerCardsError as exc:
        await message.answer(f"⚠️ Хатои FazerCards: {exc}")
        return

    offers = data.get("offers", [])
    offer_lines = [f"{o['offer_id']} — {o.get('name', '?')} — ${o.get('price_usd', '?')}" for o in offers]
    fields = data.get("fields", [])
    field_lines = [f"  key={f.get('key')} label={f.get('label')} type={f.get('type')}" for f in fields]

    text = (
        f"📦 {data.get('name', '?')} ({parts[1].strip()})\n\n"
        f"Offers:\n" + "\n".join(offer_lines[:40]) + "\n\n"
        f"Fields (барои /mapproduct лозим нест, худкор муайян мешавад):\n" + "\n".join(field_lines)
    )
    await message.answer(text[:4000])


@router.message(Command("fzr_map_levelup"))
async def fzr_map_levelup(message: Message) -> None:
    """Safely map Level Up SKUs only when the live FazerCards match is unique."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    from bot.services.fazercards import FazerCardsError, get_topup_offers, list_topup_categories

    await message.answer("🔎 Категорияҳо ва offer-ҳои воқеии FazerCards санҷида мешаванд...")
    try:
        data = await list_topup_categories(limit=500)
        categories = data.get("items", [])
        async with get_session() as session:
            cis_products = [
                p for p in await list_active_products(session, category=ProductCategory.DIAMONDS)
                if "level up" in p.name.lower()
            ]
            id_products = [
                p for p in await list_active_products(session, category=ProductCategory.FF_INDONESIA)
                if "level up" in p.name.lower()
            ]

        reports = []
        for region, products, region_hints in (
            ("СНГ", cis_products, ("cis", "ru", "russia")),
            ("Индонезия", id_products, ("indonesia", "ind", "_id")),
        ):
            if not products:
                reports.append(f"ℹ️ {region}: маҳсулоти Level Up дар база ёфт нашуд.")
                continue

            region_categories = [
                item for item in categories
                if "free fire" in str(item.get("name", "")).lower()
                and any(hint in str(item.get("category_id", "")).lower() for hint in region_hints)
            ]
            if not region_categories:
                reports.append(f"⚠️ {region}: категорияи Free Fire барои ин минтақа дар API ёфт нашуд.")
                continue

            offers_by_category = []
            for category_item in region_categories:
                category_id = str(category_item.get("category_id", ""))
                try:
                    offer_data = await get_topup_offers(category_id)
                except FazerCardsError as exc:
                    reports.append(f"⚠️ {region} / {category_id}: {exc}")
                    continue
                offers_by_category.append((category_id, offer_data.get("offers", [])))

            for product in products:
                matches = []
                for category_id, offers in offers_by_category:
                    for offer in offers:
                        offer_name = str(offer.get("name", "")).strip().lower()
                        offer_id = str(offer.get("offer_id", "")).strip()
                        # Require the exact Level Up package number; never infer
                        # a mapping from a merely similar price or unrelated SKU.
                        expected = re.search(r"level\s*up\s*package\s*(\d+)", product.name, re.I)
                        offered = re.search(r"level\s*up\s*package\s*(\d+)", offer_name, re.I)
                        if expected and offered and expected.group(1) == offered.group(1) and offer_id:
                            matches.append((category_id, offer_id, offer_name))

                if len(matches) == 1:
                    category_id, offer_id, offer_name = matches[0]
                    async with get_session() as session:
                        current = await get_product(session, product.id)
                        if current is None:
                            reports.append(f"⚠️ #{product.id} {product.name}: маҳсулот ёфт нашуд.")
                            continue
                        await set_product_fzr_mapping(session, current, category_id, offer_id)
                    reports.append(f"✅ #{product.id} {product.name} → {category_id} / {offer_id} ({offer_name})")
                elif len(matches) == 0:
                    reports.append(f"⏸ #{product.id} {product.name}: offer-и мувофиқи дақиқ ёфт нашуд; mapping дастнорас монд.")
                else:
                    choices = ", ".join(f"{cat}/{off}" for cat, off, _ in matches[:4])
                    reports.append(f"⚠️ #{product.id} {product.name}: чанд мувофиқат ёфт шуд; худкор пайваст нашуд: {choices}")

        if not reports:
            reports.append("⚠️ Маҳсулоти Level Up барои санҷиш ёфт нашуд.")
        chunk = ""
        for line in reports:
            if len(chunk) + len(line) + 1 > 3800:
                await message.answer(chunk)
                chunk = ""
            chunk += line + "\n"
        if chunk:
            await message.answer(chunk)
    except FazerCardsError as exc:
        await message.answer(f"⚠️ Хатои FazerCards API: {exc}")
    except Exception as exc:  # noqa: BLE001
        await message.answer(f"⚠️ Санҷиши Level Up анҷом нашуд: {exc}")


@router.message(Command("fzr_validate_id"))
async def fzr_validate_id(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    from bot.services.fazercards import FazerCardsError, list_validate_id_categories

    try:
        data = await list_validate_id_categories()
    except FazerCardsError as exc:
        await message.answer(f"⚠️ Хатои FazerCards: {exc}")
        return

    items = data.get("items", [])
    lines = [f"{i['category_id']} — {i.get('name', '?')}" for i in items[:60]]
    await message.answer("Бозиҳое, ки санҷиши ID доранд:\n" + "\n".join(lines) if lines else "Рӯйхат холист.")


@router.message(Command("fzr_raw"))
async def fzr_raw(message: Message) -> None:
    """Diagnostic escape hatch: not every FazerCards product line lives
    under /api/v2/topups (e.g. Telegram Stars/Premium showed up on
    reseller.fazercards.com but never in /fzr_categories) — this probes
    an arbitrary GET path with the real API key so we can find the real
    endpoint interactively instead of guessing blind."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    if len(message.text.split(maxsplit=1)) < 2:
        await message.answer(
            "Истифода: /fzr_raw &lt;path&gt;\n"
            "Мисол: /fzr_raw /api/v2/telegram/stars\n"
            "Мисол: /fzr_raw /api/v2/telegram/premium\n\n"
            "Метавонед якчанд хатро якҷоя фиристед (ҳар кадом бо /fzr_raw)."
        )
        return

    import json

    from bot.services.fazercards import FazerCardsError, _request

    for line in _batch_lines(message.text, "/fzr_raw"):
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            await message.answer(f"⚠️ Формат нодуруст: {line}")
            continue
        path = parts[1].strip()
        try:
            data = await _request("GET", path)
        except FazerCardsError as exc:
            await message.answer(f"⚠️ GET {path} — Хатои FazerCards [{exc.code}]: {exc}"[:1500])
            continue
        await message.answer((f"GET {path}\n" + json.dumps(data, ensure_ascii=False, indent=2))[:3800])


@router.message(Command("fzr_docs_search"))
async def fzr_docs_search(message: Message) -> None:
    """Searches the full FazerCards OpenAPI spec for matching paths —
    needed to find e.g. the real order-placement endpoint for Telegram
    Stars/Premium (POST .../order?) without dumping the whole multi-MB doc,
    which is far bigger than a Telegram message and would just get cut off
    uselessly by /fzr_raw's plain truncation."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Истифода: /fzr_docs_search telegram")
        return
    term = parts[1].strip().lower()

    from bot.services.fazercards import FazerCardsError, fetch_openapi_spec

    try:
        spec = await fetch_openapi_spec()
    except FazerCardsError as exc:
        await message.answer(f"⚠️ Хатои FazerCards: {exc}")
        return

    paths = spec.get("paths", {}) if isinstance(spec, dict) else {}
    matches = []
    for path, methods in paths.items():
        if term not in path.lower():
            continue
        for method, op in (methods or {}).items():
            if method.lower() not in ("get", "post", "put", "patch", "delete"):
                continue
            summary = (op or {}).get("summary") or (op or {}).get("description") or ""
            matches.append(f"{method.upper()} {path} — {summary}")

    if not matches:
        await message.answer(f"Ягон роҳ бо '{term}' дар OpenAPI docs ёфт нашуд.")
        return
    await message.answer("\n".join(matches)[:3800])


@router.message(Command("fzr_docs_path"))
async def fzr_docs_path(message: Message) -> None:
    """Full operation definition (params/requestBody/responses schema) for
    one exact path — for when /fzr_docs_search's one-line summaries aren't
    enough to confirm exact request/response field names."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    import json
    import re

    from bot.services.fazercards import FazerCardsError, fetch_openapi_spec

    parts = message.text.split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Истифода: /fzr_docs_path /api/v2/telegram/stars/buy")
        return
    path = parts[1].strip()

    try:
        spec = await fetch_openapi_spec()
    except FazerCardsError as exc:
        await message.answer(f"⚠️ Хатои FazerCards: {exc}")
        return

    op = (spec.get("paths", {}) if isinstance(spec, dict) else {}).get(path)
    if op is None:
        await message.answer(f"Роҳи '{path}' дар docs ёфт нашуд.")
        return

    op_json = json.dumps(op, ensure_ascii=False, indent=2)
    ref_names = sorted(set(re.findall(r'"\$ref":\s*"#/components/schemas/([^"]+)"', op_json)))
    components = (spec.get("components") or {}).get("schemas", {})
    chunks = [f"{path}:\n{op_json}"]
    for name in ref_names:
        schema = components.get(name)
        if schema is not None:
            chunks.append(f"Schema {name}:\n" + json.dumps(schema, ensure_ascii=False, indent=2))

    full = "\n\n".join(chunks)
    for i in range(0, len(full), 3800):
        await message.answer(full[i : i + 3800])


def _batch_lines(message_text: str, command: str) -> list[str]:
    """A pasted block of several "/command ..." lines arrives from Telegram
    as ONE message (there's no client-side way to split it into separate
    updates), so a handler that only looks at the first line silently
    drops the rest with no error — the exact "nothing happened" confusion
    that kept coming up. Instead, treat every non-empty line that starts
    with this command as its own instance to process, and fall back to
    the whole text as a single line for a normal one-line invocation."""
    lines = [ln.strip() for ln in message_text.splitlines() if ln.strip()]
    matching = [ln for ln in lines if ln.split(maxsplit=1)[0].split("@")[0].lower() == command]
    return matching or lines[:1]


@router.message(Command("mapproduct"))
async def map_product(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    lines = _batch_lines(message.text, "/mapproduct")
    processed = 0
    for line in lines:
        parts = line.split(maxsplit=3)
        if len(parts) != 4:
            await message.answer(f"⚠️ Формат нодуруст: {line}")
            processed += 1
            continue

        _, product_id_str, category_id, offer_id = parts
        if not product_id_str.isdigit():
            await message.answer(f"⚠️ product_id бояд рақам бошад: {line}")
            processed += 1
            continue

        # Each line makes a live call to FazerCards for the bonus lookup —
        # with several lines in one message that's several sequential HTTP
        # calls in one handler run. Report on each line as soon as it's
        # done (not all at the end) and never let one bad/slow line take
        # down the rest of the batch silently.
        try:
            async with get_session() as session:
                product = await get_product(session, int(product_id_str))
                if product is None:
                    await message.answer(f"⚠️ Маҳсулот #{product_id_str} ёфт нашуд.")
                    processed += 1
                    continue
                product = await set_product_fzr_mapping(session, product, category_id, offer_id)

                bonus_note = ""
                bonus = await _guess_bonus_from_offer(category_id, offer_id, product.diamonds)
                if bonus is not None:
                    product = await set_product_bonus(session, product, bonus)
                    bonus_note = (
                        f", бонус +{bonus} (ҳамагӣ {product.total_diamonds}{product.unit_label})"
                        if bonus > 0
                        else ""
                    )

            await message.answer(f"✅ #{product.id} ({product.name}) → {category_id}/{offer_id}{bonus_note}")
        except Exception as exc:  # noqa: BLE001 — one bad line must not sink the batch
            await message.answer(f"⚠️ Хатои ногаҳонӣ дар «{line}»: {exc}")
        processed += 1

    if processed == 0:
        await message.answer(
            "Истифода: /mapproduct &lt;product_id&gt; &lt;fzr_category_id&gt; &lt;fzr_offer_id&gt;\n"
            "category_id ва offer_id-ро аз /fzr_categories ва /fzr_offers гиред.\n"
            "(метавонед якчанд сатрро дар як паём фиристед)"
        )
        return

    await message.answer(
        "Барои фаъол кардани ирсоли худкор, дар Render DELIVERY_PROVIDER=fazercards гузоред.\n"
        "Агар бонус нодуруст бошад: /setbonus &lt;product_id&gt; &lt;бонус&gt;"
    )


async def _guess_bonus_from_offer(category_id: str, offer_id: str, nominal_diamonds: int) -> int | None:
    """FazerCards offer names/ids usually encode the *total* delivered
    amount (e.g. "110_diamonds" for a nominal 100-pack, a 10% bonus) — read
    it back so the bot can advertise the same bonus the supplier's own site
    shows. Returns None (leave bonus untouched) if nothing parseable was
    found, so a weird offer_id never overwrites a manually-set bonus with 0."""
    from bot.services.fazercards import FazerCardsError, get_topup_offers

    try:
        data = await get_topup_offers(category_id)
    except FazerCardsError:
        return None

    offer = next((o for o in data.get("offers", []) if o.get("offer_id") == offer_id), None)
    if offer is None:
        return None

    for source in (offer.get("offer_id", ""), offer.get("name", "")):
        match = re.search(r"\d+", source)
        if match:
            total = int(match.group())
            if total > nominal_diamonds:
                return total - nominal_diamonds
            return 0
    return None


@router.message(Command("setbonus"))
async def set_bonus(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    parts = message.text.split(maxsplit=2)
    if len(parts) != 3 or not parts[2].lstrip("-").isdigit():
        await message.answer("Истифода: /setbonus &lt;product_id&gt; &lt;бонус_диамонд&gt;\nМисол: /setbonus 1 10")
        return

    if not parts[1].isdigit():
        await message.answer("product_id бояд рақам бошад.")
        return

    async with get_session() as session:
        product = await get_product(session, int(parts[1]))
        if product is None:
            await message.answer("Маҳсулот ёфт нашуд.")
            return
        product = await set_product_bonus(session, product, int(parts[2]))

    await message.answer(
        f"✅ Маҳсулот #{product.id} ({product.name}): бонус = +{product.bonus_diamonds} "
        f"(ҳамагӣ {product.total_diamonds}{product.unit_label})."
    )


@router.message(Command("setprice"))
async def set_price(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    reports = []
    for line in _batch_lines(message.text, "/setprice"):
        parts = line.split(maxsplit=3)
        if len(parts) not in (3, 4):
            reports.append(f"⚠️ Формат нодуруст: {line}")
            continue

        if not parts[1].isdigit():
            reports.append(f"⚠️ product_id бояд рақам бошад: {line}")
            continue

        try:
            price = float(parts[2].replace(",", "."))
            cost = float(parts[3].replace(",", ".")) if len(parts) == 4 else None
            if not __import__("math").isfinite(price) or price <= 0:
                raise ValueError
            if cost is not None and (not __import__("math").isfinite(cost) or cost < 0):
                raise ValueError
        except ValueError:
            reports.append(f"⚠️ {line}: нархи фурӯш бояд мусбат ва нархи харид 0 ё зиёд бошад.")
            continue

        async with get_session() as session:
            product = await get_product(session, int(parts[1]))
            if product is None:
                reports.append(f"⚠️ Маҳсулот #{parts[1]} ёфт нашуд.")
                continue
            product = await set_product_price(session, product, price, cost)

        reports.append(
            f"✅ #{product.id} ({product.name}): нарх={format_price(product.price_somoni)}с"
            + (f", харид={product.cost_somoni:.2f}с" if cost is not None else "")
            + f", фоида={product.margin_somoni:.2f}с"
        )

    if not reports:
        await message.answer(
            "Истифода: /setprice &lt;product_id&gt; &lt;нархи_фурӯш&gt; [нархи_харид]\n"
            "Мисол: /setprice 1 8.90\nМисол бо нархи харид: /setprice 1 8.90 7.21\n"
            "(метавонед якчанд сатрро дар як паём фиристед)"
        )
        return

    await message.answer("\n".join(reports))


@router.message(Command("setname"))
async def set_name(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    reports = []
    for line in _batch_lines(message.text, "/setname"):
        parts = line.split(maxsplit=2)
        if len(parts) != 3:
            reports.append(f"⚠️ Формат нодуруст: {line}")
            continue

        if not parts[1].isdigit():
            reports.append(f"⚠️ product_id бояд рақам бошад: {line}")
            continue

        async with get_session() as session:
            product = await get_product(session, int(parts[1]))
            if product is None:
                reports.append(f"⚠️ Маҳсулот #{parts[1]} ёфт нашуд.")
                continue
            old_name = product.name
            product = await set_product_name(session, product, parts[2])

        reports.append(f'✅ #{product.id}: "{old_name}" → "{product.name}"')

    if not reports:
        await message.answer(
            "Истифода: /setname &lt;product_id&gt; &lt;номи нав&gt;\n"
            "Мисол: /setname 16 Бастаи навкорон\n"
            "(метавонед якчанд сатрро дар як паём фиристед)"
        )
        return

    await message.answer("\n".join(reports))


@router.message(Command("settgkind"))
async def set_tg_kind(message: Message) -> None:
    """Wires a TELEGRAM-category product to FazerCards' Telegram
    Stars/Premium API (see bot/services/fazercards.py) — "diamonds" then
    means star count for kind=stars, or month count (must be 3/6/12) for
    kind=premium. Without this, the product falls back to manual delivery
    like any unmapped product — same safe default as /mapproduct."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    reports = []
    for line in _batch_lines(message.text, "/settgkind"):
        parts = line.split()
        if len(parts) != 3 or parts[2] not in ("stars", "premium"):
            reports.append(f"⚠️ Формат нодуруст: {line}")
            continue
        if not parts[1].isdigit():
            reports.append(f"⚠️ product_id бояд рақам бошад: {line}")
            continue

        async with get_session() as session:
            product = await get_product(session, int(parts[1]))
            if product is None:
                reports.append(f"⚠️ Маҳсулот #{parts[1]} ёфт нашуд.")
                continue
            if product.category != ProductCategory.TELEGRAM:
                reports.append(f"⚠️ #{product.id} категорияи Telegram надорад.")
                continue
            product = await set_product_telegram_kind(session, product, parts[2])

        reports.append(f"✅ #{product.id} ({product.name}) → {product.telegram_kind}")

    if not reports:
        await message.answer(
            "Истифода: /settgkind &lt;product_id&gt; &lt;stars|premium&gt;\n"
            "Мисол: /settgkind 20 stars\n"
            "(метавонед якчанд сатрро дар як паём фиристед)"
        )
        return

    await message.answer("\n".join(reports))


@router.message(Command("adstats"))
async def adsgram_stats(message: Message) -> None:
    """Show AdsGram delivery totals; Telegram delivery is not a read receipt."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    delivered, unique_users, enabled = await get_ad_stats()
    status = "фаъол" if enabled else "танзим нашудааст"
    await message.answer(
        "📢 <b>Омори AdsGram</b>\n\n"
        f"⚙️ Ҳолат: {status}\n"
        f"📨 Рекламаҳои ба Telegram фиристодашуда: {delivered}\n"
        f"👥 Корбарони нодир: {unique_users}\n\n"
        "Эзоҳ: ин омори фиристодани паём аст, на тасдиқи хондани он."
    )


@router.message(Command("salesstats"))
async def sales_stats(message: Message) -> None:
    """All-time sales summary using confirmed/fulfilled orders only."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    completed_states = [OrderStatus.PAID, OrderStatus.DELIVERING, OrderStatus.DELIVERED]
    async with get_session() as session:
        total_orders = int(await session.scalar(select(func.count(Order.id))) or 0)
        completed_count = int(await session.scalar(
            select(func.count(Order.id)).where(Order.status.in_(completed_states))
        ) or 0)
        delivered_count = int(await session.scalar(
            select(func.count(Order.id)).where(Order.status == OrderStatus.DELIVERED)
        ) or 0)
        pending_count = int(await session.scalar(
            select(func.count(Order.id)).where(Order.status == OrderStatus.AWAITING_PAYMENT)
        ) or 0)
        totals = await session.execute(
            select(
                func.coalesce(func.sum(Order.amount_somoni), 0.0),
                func.coalesce(func.sum(Product.cost_somoni), 0.0),
            )
            .join(Product, Product.id == Order.product_id)
            .where(Order.status.in_(completed_states))
        )
        revenue, cost = totals.one()
        revenue = float(revenue or 0)
        cost = float(cost or 0)
        all_margin = revenue - cost

    await message.answer(
        "📊 <b>Ҳисоботи умумии фурӯш</b>\n\n"
        f"🧾 Ҳамаи фармоишҳо: {total_orders}\n"
        f"💰 Фармоишҳои пардохтшуда/дар иҷро: {completed_count}\n"
        f"✅ Расонида шудааст: {delivered_count}\n"
        f"⏳ Дар интизори пардохт: {pending_count}\n\n"
        f"📈 Даромади фармоишҳои тасдиқшуда: {format_price(revenue)} сомонӣ\n"
        f"📦 Арзиши харид: {format_price(cost)} сомонӣ\n"
        f"💎 Фарқи тахминии фурӯш ва харид: {format_price(all_margin)} сомонӣ\n\n"
        "Эзоҳ: ин фоидаи соф нест; комиссияи пардохт, баргардонидани маблағ ва хароҷоти дигар ҳисоб нашудаанд."
    )


@router.message(Command("walletpending"))
async def wallet_pending(message: Message) -> None:
    """List manual top-ups that require checking the real payment in the receiving account."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    from bot.db.models import WalletTopupRequest
    async with get_session() as session:
        result = await session.execute(
            select(WalletTopupRequest).where(WalletTopupRequest.status == "pending")
            .order_by(WalletTopupRequest.created_at.asc()).limit(30)
        )
        requests = list(result.scalars().all())
    if not requests:
        await message.answer("Ҳоло дархости пуркунии баланс нест.")
        return
    await message.answer(
        "⏳ Дархостҳои интизори тасдиқ (аввал маблағро дар ҳисоби қабулкунанда воқеан санҷед):\n\n"
        + "\n".join(
            f"#{r.id} — user {r.user_id} — {r.amount_somoni:.2f} сомонӣ"
            for r in requests
        )
        + "\n\nТасдиқ: /walletapprove 10"
    )


@router.message(Command("walletapprove"))
async def wallet_approve(message: Message) -> None:
    """Credit a pending top-up exactly once, after admin independently verifies receipt."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    from datetime import datetime, timezone
    from bot.db.models import WalletTopupRequest, WalletTransaction, User

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Истифода: /walletapprove 10")
        return
    req_id = int(parts[1])
    # The admin has already checked the real incoming transfer in the bank.
    # A manually generated reference keeps the command short and unique.
    payment_ref = f"admin_verified_topup:{req_id}"

    credited_user_id = None
    amount = 0.0
    async with get_session() as session:
        locked = await session.execute(select(WalletTopupRequest).where(WalletTopupRequest.id == req_id).with_for_update())
        req = locked.scalar_one_or_none()
        if req is None:
            await message.answer("Дархост ёфт нашуд.")
            return
        if req.status != "pending":
            await message.answer(f"Ин дархост аллакай ҳолати {req.status} дорад; дубора кредит намешавад.")
            return
        duplicate_ref = await session.execute(
            select(WalletTopupRequest).where(
                WalletTopupRequest.payment_reference == payment_ref,
                WalletTopupRequest.status == "approved",
            )
        )
        if duplicate_ref.scalar_one_or_none() is not None:
            await message.answer("Ин payment_reference аллакай барои пуркунии дигар истифода шудааст.")
            return
        user = await session.get(User, req.user_id)
        if user is None:
            await message.answer("Корбар дар база ёфт нашуд.")
            return
        # Unique ledger reference prevents the same request being credited twice.
        ledger_ref = f"manual_topup:{req.id}"
        existing = await session.execute(
            select(WalletTransaction).where(WalletTransaction.reference == ledger_ref)
        )
        if existing.scalar_one_or_none() is not None:
            await message.answer("Ин пуркунӣ аллакай ба баланс сабт шудааст.")
            return
        user.wallet_balance_somoni = round(float(user.wallet_balance_somoni or 0) + req.amount_somoni, 2)
        session.add(WalletTransaction(
            user_id=req.user_id, amount_somoni=req.amount_somoni,
            kind="manual_topup", reference=ledger_ref,
            note=f"payment_ref:{payment_ref}",
        ))
        req.status = "approved"
        req.payment_reference = payment_ref
        req.approved_at = datetime.now(timezone.utc)
        await session.commit()
        credited_user_id, amount = req.user_id, req.amount_somoni

    await message.answer(f"✅ Дархости #{req_id} тасдиқ шуд; {amount:.2f} сомонӣ ба баланс илова шуд.")
    try:
        await message.bot.send_message(
            credited_user_id,
            f"✅ Баланс пур шуд: +{amount:.2f} сомонӣ. Барои дидани баланс /wallet",
        )
    except Exception:
        pass


@router.callback_query(F.data.regexp(r"^wallet:approve:\d+$"))
async def wallet_topup_approve_callback(callback: CallbackQuery) -> None:
    """Admin approves a wallet top-up only after checking the actual bank credit."""
    from datetime import datetime, timezone
    from bot.db.models import WalletTopupRequest, WalletTransaction, User

    if not is_admin(callback.from_user.id):
        await callback.answer("Ин амал танҳо барои админ аст.", show_alert=True)
        return
    req_id = int(callback.data.rsplit(":", 1)[1])
    user_id = None
    amount = 0.0
    async with get_session() as session:
        locked = await session.execute(
            select(WalletTopupRequest).where(WalletTopupRequest.id == req_id).with_for_update()
        )
        req = locked.scalar_one_or_none()
        if req is None:
            await callback.answer("Дархост ёфт нашуд.", show_alert=True)
            return
        if req.status != "pending":
            await callback.answer(f"Дархост аллакай {req.status} аст.", show_alert=True)
            return
        user = await session.get(User, req.user_id)
        if user is None:
            await callback.answer("Корбар ёфт нашуд.", show_alert=True)
            return
        ledger_ref = f"manual_topup:{req.id}"
        existing = await session.execute(
            select(WalletTransaction).where(WalletTransaction.reference == ledger_ref)
        )
        if existing.scalar_one_or_none() is not None:
            await callback.answer("Ин дархост аллакай ба баланс гузаронида шудааст.", show_alert=True)
            return
        payment_ref = f"admin_verified_topup:{req.id}"
        user.wallet_balance_somoni = round(float(user.wallet_balance_somoni or 0) + req.amount_somoni, 2)
        session.add(WalletTransaction(
            user_id=req.user_id, amount_somoni=req.amount_somoni,
            kind="manual_topup", reference=ledger_ref,
            note=f"payment_ref:{payment_ref}",
        ))
        req.status = "approved"
        req.payment_reference = payment_ref
        req.approved_at = datetime.now(timezone.utc)
        await session.commit()
        user_id, amount = req.user_id, req.amount_somoni

    try:
        await callback.bot.send_message(
            user_id,
            f"✅ Пардохти шумо тасдиқ шуд! Ба баланс +{amount:.2f} сомонӣ илова шуд.\nБарои дидани баланс: /wallet",
        )
    except Exception:
        pass
    try:
        await callback.message.edit_caption(
            caption=(callback.message.caption or "") + "\n\n✅ ТАСДИҚ ШУД — баланс пур карда шуд.",
            reply_markup=None,
        )
    except Exception:
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
    await callback.answer("Тасдиқ шуд; баланс як бор пур карда шуд.")


@router.callback_query(F.data.regexp(r"^wallet:reject:\d+$"))
async def wallet_topup_reject_callback(callback: CallbackQuery) -> None:
    """Reject a pending wallet top-up without crediting any balance."""
    from bot.db.models import WalletTopupRequest

    if not is_admin(callback.from_user.id):
        await callback.answer("Ин амал танҳо барои админ аст.", show_alert=True)
        return
    req_id = int(callback.data.rsplit(":", 1)[1])
    user_id = None
    async with get_session() as session:
        locked = await session.execute(
            select(WalletTopupRequest).where(WalletTopupRequest.id == req_id).with_for_update()
        )
        req = locked.scalar_one_or_none()
        if req is None:
            await callback.answer("Дархост ёфт нашуд.", show_alert=True)
            return
        if req.status != "pending":
            await callback.answer(f"Дархост аллакай {req.status} аст.", show_alert=True)
            return
        req.status = "rejected"
        user_id = req.user_id
        await session.commit()
    try:
        await callback.bot.send_message(
            user_id,
            f"❌ Дархости пуркунии баланс #{req_id} рад шуд. Агар фикр мекунед хато шудааст, ба @ehson_o9 нависед.",
        )
    except Exception:
        pass
    try:
        await callback.message.edit_caption(
            caption=(callback.message.caption or "") + "\n\n❌ РАД ШУД — баланс тағйир дода нашуд.",
            reply_markup=None,
        )
    except Exception:
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
    await callback.answer("Дархост рад шуд.")


@router.message(Command("announce_new_bot"))
async def announce_new_bot(message: Message) -> None:
    """Send a one-time migration notice to users of the legacy bot.

    Preview first; require the explicit /announce_new_bot SEND confirmation.
    Run this only while BOT_TOKEN still belongs to the OLD bot.
    """
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return

    confirmation = (message.text or "").strip().split(maxsplit=1)
    if len(confirmation) != 2 or confirmation[1].strip().upper() != "SEND":
        await message.answer(
            "📣 <b>Эълон барои кӯчидан ба боти нав</b>\n\n"
            "Салом! 💎 Барои харидани алмосҳои Free Fire ва гирифтани хабарҳои нав "
            "ба боти нави расмии FF MARGEDAR гузаред:\n"
            "👉 https://t.me/FF_MARGEDAR_BOT\n\n"
            "Лутфан ботро кушоед ва /start-ро пахш кунед.\n\n"
            "Барои фиристодани ин эълон ба ҳамаи корбарони сабтшуда, "
            "пас аз санҷидани матн фармони зеринро фиристед:\n"
            "<code>/announce_new_bot SEND</code>\n\n"
            "⚠️ Ин фармонро танҳо дар боти кӯҳна иҷро кунед."
        )
        return

    async with get_session() as session:
        if await get_setting(session, "legacy_bot_migration_announcement_sent") == "1":
            await message.answer(
                "ℹ️ Эълони кӯчидан аллакай фиристода шудааст. Барои пешгирии паёмҳои такрорӣ "
                "фармон дигар кор намекунад."
            )
            return
        user_ids = await list_all_user_ids(session)

    if not user_ids:
        await message.answer("Корбарони сабтшуда ёфт нашуданд; эълон фиристода нашуд.")
        return

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="🚀 Кушодани боти нави FF MARGEDAR",
                url="https://t.me/FF_MARGEDAR_BOT",
            )
        ]]
    )
    announcement = (
        "💎 <b>FF MARGEDAR — БОТИ НАВ!</b>\n\n"
        "Салом! Мо боти худро нав кардем, то харидани алмосҳои Free Fire "
        "бароятон қулайтар шавад. 🎮\n\n"
        "👉 Ба боти нави расмӣ гузаред: <b>@FF_MARGEDAR_BOT</b>\n"
        "Пас аз кушодан тугмаи <b>/start</b>-ро пахш кунед.\n\n"
        "⭐ Барои нархнома, фармоиш ва дастгирӣ аз боти нав истифода баред.\n"
        "Ташаккур, ки бо FF MARGEDAR ҳастед! 💚"
    )

    sent = 0
    blocked = 0
    failed = 0
    for user_id in user_ids:
        try:
            await message.bot.send_message(
                chat_id=user_id,
                text=announcement,
                reply_markup=keyboard,
                disable_web_page_preview=True,
            )
            sent += 1
        except Exception as exc:
            # Keep the batch running if a user blocked the old bot or Telegram
            # temporarily rejects a delivery; do not log message contents/tokens.
            name = type(exc).__name__
            if name in {"TelegramForbiddenError", "TelegramBadRequest"}:
                blocked += 1
            else:
                failed += 1
                if name == "TelegramRetryAfter":
                    await asyncio.sleep(min(getattr(exc, "retry_after", 1), 30))
        await asyncio.sleep(0.05)

    async with get_session() as session:
        await set_setting(session, "legacy_bot_migration_announcement_sent", "1")

    await message.answer(
        "📊 <b>Натиҷаи эълон</b>\n"
        f"👥 Корбарон дар база: {len(user_ids)}\n"
        f"✅ Фиристода шуд: {sent}\n"
        f"🚫 Ботро баста/чат дастнорас: {blocked}\n"
        f"⚠️ Хатогиҳои дигар: {failed}\n\n"
        "Эълон танҳо аз боти кӯҳна фиристода мешавад. Корбарон бояд боти навро "
        "худашон кушода /start пахш кунанд."
    )


@router.message(Command("setalmazonprices"))
async def set_almaz_tj_prices(message: Message) -> None:
    """Run the safe catalog migration immediately for an admin."""
    if not is_admin(message.from_user.id):
        await _reject_non_admin(message)
        return
    from bot.db.seed import seed_default_products

    async with get_session() as session:
        await seed_default_products(session)
        result = await session.execute(
            select(Product).where(
                Product.category == ProductCategory.DIAMONDS,
                Product.is_active.is_(True),
            ).order_by(Product.id.asc())
        )
        products = list(result.scalars().all())
    target_units = {110, 341, 572, 1166, 2398, 6160, 90, 450, 2600}
    lines = [
        f"• {p.display_name} — {p.price_somoni:.2f} сомонӣ"
        for p in products if p.diamonds in target_units
    ]
    await message.answer(
        "✅ <b>Нархнома ва бастаҳои такрорӣ ислоҳ шуданд</b>\n\n"
        + "\n".join(lines)
        + "\n\nБастаҳои бонусӣ ва бастаҳои такрорӣ муттаҳид/пинҳон шуданд."
    )
