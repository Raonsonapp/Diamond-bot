import logging
import re

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from bot.config import config
from bot.db.models import Order, Product, ProductCategory
from bot.formatting import format_price


# Custom emoji icons are loaded from the owner's Telegram emoji pack at startup.
# If the pack is unavailable or the bot cannot use custom emoji, ordinary
# Unicode emoji remain as a safe fallback.
CUSTOM_EMOJI_IDS: dict[str, str] = {}

_BUTTON_EMOJI_RE = re.compile(r"[\U0001F000-\U0001FAFF\U0001FC00-\U0001FFFF\u2300-\u23FF\u2600-\u27BF\uFE0E\uFE0F\u200D\u20E3\U0001F1E6-\U0001F1FF]+")


async def initialize_custom_emoji_icons(bot) -> None:
    """Load custom emoji IDs from https://t.me/addemoji/FFMargedar."""
    try:
        sticker_set = await bot.get_sticker_set(name="FFMargedar")
        loaded: dict[str, str] = {}
        for sticker in sticker_set.stickers:
            emoji = getattr(sticker, "emoji", None)
            custom_id = getattr(sticker, "custom_emoji_id", None)
            if emoji and custom_id:
                loaded.setdefault(emoji, custom_id)
        CUSTOM_EMOJI_IDS.clear()
        CUSTOM_EMOJI_IDS.update(loaded)
        logging.info("Loaded %s custom emoji button icons from FFMargedar pack", len(loaded))
    except Exception:
        logging.exception("Could not load FFMargedar custom emoji pack; using standard button icons")


def _custom_icon(emoji: str) -> str | None:
    return CUSTOM_EMOJI_IDS.get(emoji)


def _button(*, text: str, style: str | None = None, **kwargs) -> InlineKeyboardButton:
    """Create a centered inline button label while preserving its Unicode emoji."""
    if style is None:
        label = text.lower()
        if any(word in label for word in ("дастгир", "бекор", "рад", "❌")):
            style = "danger"
        elif any(word in label for word in (
            "бозиҳо", "пур кардани баланс", "донат", "харидан", "харид",
            "пардохт", "тасдиқ", "муваффақ", "дода шуд", "идома", "кушодани пардохт",
        )):
            style = "success"
        else:
            style = "primary"

    # These are not valid InlineKeyboardButton fields in the current Bot API.
    # Keep emoji in the actual text so Telegram displays them beside every label.
    kwargs.pop("icon_emoji", None)
    kwargs.pop("wide", None)
    kwargs.pop("icon_custom_emoji_id", None)
    return InlineKeyboardButton(text=text, style=style, **kwargs)


def persistent_menu_keyboard() -> ReplyKeyboardMarkup:
    """A single persistent bottom button, like the competitor bot's Menu button."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📋 Меню", style="primary")]],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Менюро пахш кунед",
    )


def sponsor_gate_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="📢 Ба канали отзивҳо ҳамроҳ шудан", url=config.review_channel_url)],
            [_button(text="✅ Санҷидан", callback_data="sponsor:check")],
        ]
    )


def terms_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[_button(text="✅ Қабул мекунам", callback_data="terms:accept")]]
    )


def main_menu_keyboard() -> InlineKeyboardMarkup:
    # Telegram native button styles are limited to primary (blue),
    # success (green), and danger (red). Use them intentionally by action.
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _button(text="🎮 Бозиҳо", callback_data="menu:games", style="success"),
                _button(text="✈️ Telegram", callback_data="menu:telegram", style="primary"),
            ],
            [
                _button(text="👛 Ҳамён", callback_data="wallet:open", style="primary"),
                _button(text="➕ Пур кардани баланс", callback_data="wallet:topup_menu", style="success"),
            ],
            [
                _button(text="🔑 API-и шахсӣ", callback_data="api:open", style="danger"),
                _button(text="👤 Профил", callback_data="menu:profile", style="primary"),
            ],
            [
                _button(text="🎮 Танзимоти Free Fire", url="https://taj-donator-storefront.vercel.app/ff-settings", style="success"),
            ],
            [
                _button(text="🤝 Реферал", callback_data="menu:referral", style="primary"),
                _button(text="🎁 Бонус", callback_data="menu:bonus", style="success"),
            ],
            [
                _button(text="🆘 Дастгирӣ", callback_data="menu:contact", style="danger"),
            ],
            [
                _button(text="⭐ Отзив", callback_data="menu:reviews", style="success"),
                _button(text="❓ Саволҳои маъмул", callback_data="menu:faq", style="primary"),
            ],
            [
                _button(text="ℹ️ Маълумот", callback_data="menu:about", style="primary"),
            ],
        ]
    )


def review_channel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="⭐ Канали отзивҳо", url=config.review_channel_url)],
            [_button(text="📢 Канали хабарҳои TAJ DONATOR", url=config.shop_channel_url)],
            [_button(text="🔙 Ба меню", callback_data="menu:main")],
        ]
    )


def games_menu_keyboard() -> InlineKeyboardMarkup:
    """Uniform wide game buttons with centered labels."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="🔥 Free Fire — СНГ", callback_data="region:ff_cis", icon_emoji="🔥", wide=True)],
            [_button(text="🔥 Free Fire — Индонезия", callback_data="region:ff_indonesia", icon_emoji="🔥", wide=True)],
            [_button(text="🎯 PUBG Mobile", callback_data="game:pubg", icon_emoji="🎯", wide=True)],
            [_button(text="🔙 Ба меню", callback_data="menu:main", wide=True)],
        ]
    )


def free_fire_product_types_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="💎 Алмазҳо", callback_data="fftype:packages", wide=True)],
            [_button(text="🎁 Level Up", callback_data="fftype:levelup", wide=True)],
            [_button(text="⬅️ Иваз кардани минтақа", callback_data="ff:region", wide=True)],
            [_button(text="🏠 Менюи асосӣ", callback_data="menu:main", wide=True)],
        ]
    )


def telegram_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="⭐ Telegram Stars", callback_data="menu:telegram_stars", icon_emoji="⭐")],
            [_button(text="💎 Telegram Premium", callback_data="menu:telegram_premium", icon_emoji="💎")],
            [_button(text="🔙 Ба меню", callback_data="menu:main")],
        ]
    )


def profile_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="📦 Фармоишҳои ман", callback_data="menu:myorders")],
            [_button(text="🏆 Топ харидорон", callback_data="menu:top_buyers")],
            [_button(text="🎖 Топ рефералдорон", callback_data="menu:top_referrers")],
            [_button(text="🔙 Ба меню", callback_data="menu:main")],
        ]
    )


def referral_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="🎖 Топ рефералдорон", callback_data="menu:top_referrers")],
            [_button(text="🔙 Ба меню", callback_data="menu:main")],
        ]
    )


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[_button(text="🔙 Ба меню", callback_data="menu:main")]]
    )


def contact_keyboard() -> InlineKeyboardMarkup:
    """Offer Telegram-only support; never expose phone or WhatsApp details."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="💬 Навиштан ба дастгирӣ дар Telegram", url=config.support_telegram_url)],
            [_button(text="📢 Канали хабарҳои TAJ DONATOR", url=config.shop_channel_url)],
            [_button(text="⭐ Канали отзивҳо", url=config.review_channel_url)],
            [_button(text="🔙 Ба меню", callback_data="menu:main")],
        ]
    )

def _product_label(p: Product) -> str:
    # Keep compact, recognizable icons on every product button, similar to
    # the competitor's list: diamond packs use a diamond, vouchers a ticket.
    if p.name[:1].isdigit():
        bonus = f" (+{p.bonus_diamonds} бонус)" if p.bonus_diamonds else ""
        icon = "🎯" if p.category == ProductCategory.PUBG_MOBILE else "💎"
        label = p.name if p.category == ProductCategory.PUBG_MOBILE else f"{p.diamonds}{bonus} {p.unit_label}"
        return f"{icon} {label} — {format_price(p.price_somoni)} сомонӣ"
    name = p.name.lower()
    if "лайт" in name or "lite" in name or "ваучер" in name:
        icon = "🎟️"
    elif "ҳафта" in name or "weekly" in name:
        icon = "🗓️"
    elif "моҳ" in name or "monthly" in name:
        icon = "📅"
    else:
        icon = "🎁"
    return f"{icon} {p.name} — {format_price(p.price_somoni)} сомонӣ"


def products_keyboard(
    products: list[Product],
    category: ProductCategory,
    telegram_kind: str | None = None,
    allow_cart: bool = True,
) -> InlineKeyboardMarkup:
    # Symmetric invisible padding widens one-column catalog buttons and
    # centers the product label rather than leaving it at the left edge.
    rows = [
        [_button(text=_product_label(p), callback_data=f"product:{p.id}", wide=True)]
        for p in products
    ]
    # Free Fire (fixed official denominations only, per the admin) and
    # Bigo Live (FazerCards only sells fixed package sizes for it — no
    # sensible "any amount" quote to interpolate) both skip this button.
    # Telegram Premium is fixed 3/6/12-month plans too (any other number of
    # months isn't a real FazerCards offer) — only Stars is a flat rate
    # that any quantity in range can be quoted from.
    if category == ProductCategory.TELEGRAM and telegram_kind == "stars":
        rows.append(
            [_button(text="✏️ Миқдори дигар", callback_data=f"product:custom:{category.value}")]
        )
    if category == ProductCategory.DIAMONDS and allow_cart:
        rows.append(
            [_button(text="🛒 Якчанд бастаро якҷоя харидан", callback_data=f"cartmode:{category.value}")]
        )
    rows.append(
        [_button(text="⬅️ Бозгашт", callback_data="catalog:back", wide=True)]
    )
    rows.append(
        [_button(text="🏠 Менюи асосӣ", callback_data="menu:main", wide=True)]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cart_select_keyboard(
    products: list[Product],
    category: ProductCategory,
    selected_ids: set[int],
    quantities: dict[str, int] | None = None,
) -> InlineKeyboardMarkup:
    """Multi-item cart with per-SKU quantity controls."""
    quantities = quantities or {}
    rows = []
    total = 0.0
    item_count = 0
    for p in products:
        qty = max(0, int(quantities.get(str(p.id), 0)))
        mark = "✅" if qty > 0 else "⬜"
        rows.append([_button(text=f"{mark} {_product_label(p)}", callback_data=f"cartitem:{p.id}")])
        if qty > 0:
            total += p.price_somoni * qty
            item_count += qty
            rows.append([
                _button(text="➖", callback_data=f"cartqty:dec:{p.id}"),
                _button(text=f"{qty} дона", callback_data="cartqty:noop:0"),
                _button(text="➕", callback_data=f"cartqty:inc:{p.id}"),
            ])
    if item_count:
        rows.append([
            _button(
                text=f"🛍 Идома ({item_count} адад — {format_price(total)} сомонӣ)",
                callback_data="cart:checkout",
            )
        ])
    rows.append([_button(text="🔙 Якто-якто харидан", callback_data=f"cartmode:exit:{category.value}")])
    rows.append([_button(text="🔙 Ба меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def reuse_recipient_keyboard(recipient: str, label_suffix: str = "") -> InlineKeyboardMarkup:
    # Accept either one legacy ID or a list of (player_id, in-game name).
    entries = recipient if isinstance(recipient, list) else [(recipient, None)]
    rows = []
    for player_id, player_name in entries[:3]:
        name = f" · {player_name}" if player_name else ""
        rows.append([_button(
            text=f"✅ {player_id}{name}"[:64],
            callback_data=f"reuseid:{player_id}",
        )])
    rows.extend([
        [_button(text="⬅️ Бозгашт ба бастаҳо", callback_data="catalog:back")],
        [_button(text="🏠 Менюи асосӣ", callback_data="menu:main")],
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def payment_link_keyboard(pay_url: str | None = None) -> InlineKeyboardMarkup:
    rows = []
    if pay_url:
        rows.append([_button(text="💳 Кушодани пардохт", url=pay_url)])
    rows.append([_button(text="🔄 Бонки дигарро интихоб кардан", callback_data="payment:change_bank")])
    rows.append([_button(text="🏠 Ба меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def change_payment_method_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [_button(text=label, callback_data=f"bankchange:{key}")]
        for key, label in PAYMENT_METHODS
    ]
    rows.append([_button(text="⬅️ Бозгашт ба пардохт", callback_data="payment:back")])
    rows.append([_button(text="🏠 Менюи асосӣ", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# All four route to the exact same receiving card (config.receiving_card_number)
# — Tajikistan's interbank card-to-card transfer works from any bank's app to
# any other bank's card, so there's no real difference in *where the money
# goes*, only in which bank the customer already has open. Keeping them as
# separate buttons (labelled with each bank's own name, same as a competitor
# bot's payment picker) rather than one generic "Пардохт" is purely so a
# customer immediately recognizes their own bank instead of wondering whether
# a "DC" card accepts a transfer from, say, their Eskhata app.
PAYMENT_METHODS = [
    ("dc", "💙 Душанбе Сити"),
    ("alif", "🟢 Алиф Мобайл"),
]
# Plain bank names (no emoji) for reuse outside the picker button labels —
# e.g. the post-delivery receipt's "Усули пардохт" line (see
# customer.show_receipt).
BANK_HINT_NAMES = {key: label.split(" ", 1)[1] for key, label in PAYMENT_METHODS}


def payment_method_keyboard() -> InlineKeyboardMarkup:
    rows = [[_button(text=label, callback_data=f"paymethod:{key}")] for key, label in PAYMENT_METHODS]
    rows.append([_button(text="👛 Пардохт аз ҳамён", callback_data="order:pay_wallet")])
    rows.append([_button(text="⬅️ Бозгашт / бекор кардани фармоиш", callback_data="order:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def review_prompt_keyboard(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="✍️ Навиштани отзыв", callback_data=f"review:write:{order_id}")],
            [_button(text="⏭ Гузарондан", callback_data=f"review:skip:{order_id}")],
        ]
    )


def receipt_keyboard(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="🧾 Чеки муваффақ", callback_data=f"receipt:{order_id}")]
        ]
    )


def free_fire_region_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_button(text="🌐 СНГ", callback_data="region:ff_cis")],
            [_button(text="🇮🇩 ИНДОНЕЗИЯ", callback_data="region:ff_indonesia")],
            [_button(text="⬅️ Бозгашт ба бозиҳо", callback_data="menu:games")],
            [_button(text="🏠 Менюи асосӣ", callback_data="menu:main")],
        ]
    )


def confirm_order_keyboard(offer_balance_payment: bool = False, offer_wallet_payment: bool = False) -> InlineKeyboardMarkup:
    rows = []
    if offer_balance_payment:
        rows.append(
            [_button(text="💰 Пардохт аз баланси реферал", callback_data="order:pay_balance")]
        )
    if offer_wallet_payment:
        rows.append(
            [_button(text="👛 Пардохт аз ҳамён", callback_data="order:pay_wallet")]
        )
    rows.append([_button(text="✅ Тасдиқ (бо чек)", callback_data="order:confirm", style="success")])
    rows.append([_button(text="❌ Бекор кардани фармоиш", callback_data="order:cancel", style="danger")])
    rows.append([_button(text="⬅️ Бозгашт ба бастаҳо", callback_data="catalog:back")])
    rows.append([_button(text="🏠 Менюи асосӣ", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_order_keyboard(order: Order) -> InlineKeyboardMarkup:
    rows = []
    if order.status.value == "awaiting_payment":
        rows.append([
            _button(text="✅ Тасдиқ", callback_data=f"admin:paid:{order.id}"),
            _button(text="❌ Рад", callback_data=f"admin:reject:{order.id}", style="danger"),
        ])
    elif order.status.value in ("paid", "delivering"):
        rows.append(
            [
                _button(
                    text="📦 Дода шуд (Delivered)", callback_data=f"admin:delivered:{order.id}"
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)
