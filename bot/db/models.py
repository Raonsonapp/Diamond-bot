import enum
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class OrderStatus(str, enum.Enum):
    AWAITING_PAYMENT = "awaiting_payment"
    PAID = "paid"
    DELIVERING = "delivering"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    FAILED = "failed"


class ProductCategory(str, enum.Enum):
    DIAMONDS = "diamonds"  # Free Fire diamonds — recipient is a player ID
    TELEGRAM = "telegram"  # Telegram Stars/Premium — recipient is a @username
    BIGO_LIVE = "bigo_live"  # Bigo Live diamonds (gifting currency) — recipient is a Bigo ID
    PUBG_MOBILE = "pubg_mobile"  # PUBG Mobile UC and in-game packs
    FF_INDONESIA = "ff_indonesia"  # Free Fire Indonesia-server diamonds — much
    # cheaper per-diamond than the regular DIAMONDS tiers, so it needs its own
    # category (mixing the two would corrupt the custom-amount breakpoint
    # interpolation, same reasoning as BIGO_LIVE) — recipient is a player ID


class User(Base):
    # Prefixed (not just "users") to never collide with a table Supabase's
    # own project templates create — a fresh Supabase project created from
    # the "User Management Starter" quickstart ships a public.users table
    # with a UUID primary key linked to auth.users; create_all() sees a
    # table already named "users" and skips creating ours, leaving every
    # query here trying to compare our bigint Telegram IDs against that
    # table's UUID id ("operator does not exist: uuid = bigint").
    __tablename__ = "bot_users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # Telegram user id
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(24), nullable=True, index=True)
    telegram_photo_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    accepted_terms_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    referred_by: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("bot_users.id"), nullable=True
    )
    referral_balance: Mapped[float] = mapped_column(Float, default=0.0)
    # Customer prepaid wallet, separate from referral rewards.
    wallet_balance_somoni: Mapped[float] = mapped_column(Float, default=0.0)

    orders: Mapped[list["Order"]] = relationship(back_populates="user")


class FFDeviceSettings(Base):
    """Customer-owned Free Fire device/performance preferences shared by web and Telegram."""
    __tablename__ = "bot_ff_device_settings"

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bot_users.id"), primary_key=True)
    device_model: Mapped[str] = mapped_column(String(100), default="")
    ram_gb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    storage_gb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    refresh_rate_hz: Mapped[int | None] = mapped_column(Integer, nullable=True)
    graphics: Mapped[str] = mapped_column(String(24), default="smooth")
    frame_rate: Mapped[str] = mapped_column(String(24), default="high")
    battery_mode: Mapped[str] = mapped_column(String(24), default="balanced")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Product(Base):
    """A diamond package or Telegram Stars/Premium package the bot sells."""

    __tablename__ = "bot_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64))
    category: Mapped[ProductCategory] = mapped_column(
        Enum(ProductCategory), default=ProductCategory.DIAMONDS
    )
    diamonds: Mapped[int] = mapped_column(Integer)  # unit count: diamonds, or Stars
    # Extra units the supplier throws in on top of `diamonds` for this pack
    # (e.g. FazerCards' "110_diamonds" offer for a 100-pack = 10 bonus) —
    # set automatically by /mapproduct from the live offer, so the bot can
    # advertise the same bonus the supplier's own site shows.
    bonus_diamonds: Mapped[int] = mapped_column(Integer, default=0)
    price_somoni: Mapped[float] = mapped_column(Float)
    cost_somoni: Mapped[float] = mapped_column(Float, default=0.0)
    is_active: Mapped[bool] = mapped_column(default=True)
    # FazerCards (api.fzr.cards) mapping — set via /mapproduct once known
    # from /fzr_categories + /fzr_offers. Empty means: no auto-delivery for
    # this product, falls back to manual fulfillment.
    fzr_category_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fzr_offer_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Telegram Stars/Premium go through a completely different FazerCards
    # API (POST .../buy with {username, quantity|months} — no
    # category_id/offer_id concept at all), so this marks which of the two
    # a TELEGRAM-category product is; "diamonds" doubles as star count or
    # month count depending on which. None means: not wired to that API,
    # falls back to manual fulfillment like any unmapped product.
    telegram_kind: Mapped[str | None] = mapped_column(String(16), nullable=True)

    @property
    def margin_somoni(self) -> float:
        return round(self.price_somoni - self.cost_somoni, 2)

    @property
    def unit_label(self) -> str:
        if self.category in (ProductCategory.DIAMONDS, ProductCategory.FF_INDONESIA):
            return "💎"
        if self.category == ProductCategory.BIGO_LIVE:
            return "💠"
        return "⭐"

    @property
    def total_diamonds(self) -> int:
        return self.diamonds + self.bonus_diamonds

    @property
    def receipt_name(self) -> str:
        """Receipt label based on the mapped supplier offer, not a hard-coded sample."""
        label = self.display_name
        if self.category in (ProductCategory.DIAMONDS, ProductCategory.FF_INDONESIA):
            # Only claim an exact delivered quantity when this product is mapped
            # to a real supplier offer. /mapproduct derives bonus_diamonds from
            # the live FazerCards offer name/ID.
            if self.fzr_category_id and self.fzr_offer_id and self.total_diamonds > 0:
                quantity = self.total_diamonds
                if str(quantity) not in label:
                    return f"{label} — {quantity} алмос"
                return label.replace(self.unit_label, "алмос")
        return label

    @property
    def display_name(self) -> str:
        """Human-readable label for order confirmations, cart/delivery
        summaries, and admin notifications — a real quantity pack ("100
        диамонд") shows its diamond count, while a voucher/bundle
        ("Newbie Bundle") whose `diamonds` field is just an internal
        placeholder shows its actual name instead, so it's never
        misread as literally "1 diamond"."""
        if self.name[:1].isdigit():
            bonus = f" (+{self.bonus_diamonds} бонус)" if self.bonus_diamonds else ""
            return f"{self.diamonds}{bonus}{self.unit_label}"

        # Translate common Free Fire voucher names for customer-facing
        # product cards, receipts, and review-channel announcements.
        import re
        name = self.name.strip()
        lower_name = name.casefold()
        if "weekly" in lower_name:
            return "Ваучери ҳафтаина"
        if "monthly" in lower_name:
            return "Ваучери моҳона"
        if "lite" in lower_name and ("voucher" in lower_name or "ваучер" in lower_name):
            return "Ваучери Лайт"
        if "voucher" in lower_name or "ваучер" in lower_name:
            return re.sub(r"(?i)voucher", "ваучер", name)
        return name


class Order(Base):
    __tablename__ = "bot_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bot_users.id"))
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey("bot_products.id"))
    # Free Fire player ID (diamonds) or @username (Telegram Stars/Premium),
    # depending on the product's category.
    ff_player_id: Mapped[str] = mapped_column(String(32))
    # Resolved in-game account name returned by FazerCards, if available.
    player_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    amount_somoni: Mapped[float] = mapped_column(Float)
    paid_with_referral_balance: Mapped[bool] = mapped_column(default=False)
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus), default=OrderStatus.AWAITING_PAYMENT
    )
    payment_provider: Mapped[str] = mapped_column(String(32), default="manual")
    payment_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # Which bank the customer said they'd pay from (see keyboards.PAYMENT_METHODS,
    # e.g. "dc"/"amonat"/"alif") — purely cosmetic (see PaymentProvider.create_invoice),
    # kept only so the post-delivery receipt (see keyboards.receipt_keyboard /
    # customer.show_receipt) can display a real "усули пардохт" line instead of
    # a generic one. None for referral-balance orders or any order created
    # before this column existed.
    bank_hint: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # Shared token for orders created together in one "buy several packs at
    # once" checkout — one payment/invoice covers the whole group, and
    # admin Paid/Delivered taps cascade to every order sharing this value.
    # Null for ordinary single-product orders.
    cart_group_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    admin_note: Mapped[str | None] = mapped_column(String(256), nullable=True)
    # SHA-256 of the payment-proof photo bytes, so the same screenshot can't
    # be reused across orders without the admin being warned. Not a
    # substitute for actually checking the bank app — just catches replay.
    payment_proof_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # When the customer actually submitted a receipt (photo/document) for
    # this order — separate from payment_proof_hash (fraud-replay check,
    # photos only) so the admin can see who has sent *something* even for
    # document-type receipts, before deciding to confirm.
    proof_submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Telegram message_id of the "⏳ processing..." progress-bar message
    # sent to the customer right after payment is confirmed (see
    # bot/services/fulfillment.py) — kept so whichever event finishes the
    # order (immediate auto-delivery success, or the admin's later manual
    # /delivered) can edit that same message to its final state instead of
    # leaving it stuck mid-animation.
    progress_message_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped["User"] = relationship(back_populates="orders")
    product: Mapped["Product"] = relationship()


class Contest(Base):
    """A time-boxed referral race ("first to invite N people wins a
    prize"). Only one is meant to be active at a time — see
    get_active_contest() in repo.py."""

    __tablename__ = "bot_contests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    prize_name: Mapped[str] = mapped_column(String(128))
    target_referrals: Mapped[int] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    winner_user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("bot_users.id"), nullable=True)
    winner_announced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)


class BotSetting(Base):
    """Tiny persistent key-value store for admin-toggleable runtime flags
    (e.g. maintenance mode) — a DB row rather than an in-memory flag or env
    var so it survives a Render restart/redeploy instead of silently
    resetting and re-accepting payments the admin meant to keep blocked."""

    __tablename__ = "bot_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(256))


class SmsLogEntry(Base):
    """Every bank deposit SMS the webhook (bot/services/sms_webhook.py)
    ever parsed, matched or not. Exists so a customer's payment-proof
    screenshot (bot/handlers/customer.py's receive_payment_proof) can
    actively re-check "did a matching SMS already arrive?" for its own
    specific order — closing the gap where the webhook's own amount-only
    matching was ambiguous (several pending orders, same amount) or fired
    before the order even existed, without the admin needing to eyeball
    every single screenshot by hand."""

    __tablename__ = "bot_sms_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    amount_somoni: Mapped[float] = mapped_column(Float)
    kod: Mapped[str | None] = mapped_column(String(64), nullable=True)
    raw_text: Mapped[str] = mapped_column(String(512))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    # Set once this SMS has been used to confirm an order — either
    # immediately by the webhook's own amount-match, or later by a
    # customer's proof-submission cross-check — so the same SMS can never
    # be claimed by two different orders.
    matched_order_id: Mapped[int | None] = mapped_column(Integer, nullable=True)


class AdsGramEvent(Base):
    """Audit log for AdsGram ads accepted by Telegram for delivery.

    This records delivery, not proof that a person actually read the message.
    """
    __tablename__ = "bot_adsgram_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    event_type: Mapped[str] = mapped_column(String(24), default="delivered", index=True)
    message_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class CustomerApiKey(Base):
    """One API credential per Telegram customer; only its SHA-256 hash is stored."""
    __tablename__ = "bot_customer_api_keys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bot_users.id"), unique=True, index=True)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    key_prefix: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class WalletTransaction(Base):
    """Append-only wallet ledger; reference is unique to prevent duplicate credit/debit."""
    __tablename__ = "bot_wallet_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bot_users.id"), index=True)
    amount_somoni: Mapped[float] = mapped_column(Float)  # positive credit, negative debit
    kind: Mapped[str] = mapped_column(String(24))
    reference: Mapped[str] = mapped_column(String(128), unique=True)
    note: Mapped[str | None] = mapped_column(String(256), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class WalletTopupRequest(Base):
    """Manual wallet top-up awaiting admin verification of the actual transfer."""
    __tablename__ = "bot_wallet_topup_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bot_users.id"), index=True)
    amount_somoni: Mapped[float] = mapped_column(Float)
    bank: Mapped[str] = mapped_column(String(16), default="dc")
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    payment_reference: Mapped[str | None] = mapped_column(String(128), nullable=True, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ApiOrderRequest(Base):
    """Idempotency record for API purchases, scoped to one customer."""
    __tablename__ = "bot_api_order_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bot_users.id"), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(128))
    product_id: Mapped[int] = mapped_column(Integer)
    recipient: Mapped[str] = mapped_column(String(32))
    order_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_api_order_idempotency"),
    )


class ApiAccessPin(Base):
    """Hashed four-digit PIN used to gate the personal API section in Telegram."""
    __tablename__ = "bot_api_access_pins"

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bot_users.id"), primary_key=True)
    pin_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ReferralMilestoneAward(Base):
    """One-time record that a referral milestone prize has been unlocked."""
    __tablename__ = "bot_referral_milestone_awards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bot_users.id"), index=True)
    milestone: Mapped[int] = mapped_column(Integer)
    reward_name: Mapped[str] = mapped_column(String(128))
    reward_value_somoni: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(16), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "milestone", name="uq_referral_milestone_award"),
    )


class BonusRaffleEntry(Base):
    """One ticket for each successfully delivered purchase in the 25-order raffle."""
    __tablename__ = "bot_bonus_raffle_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("bot_orders.id"), unique=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bot_users.id"), index=True)
    round_number: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    is_winner: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class BonusRaffleDraw(Base):
    """Persistent record of each completed 25-purchase draw."""
    __tablename__ = "bot_bonus_raffle_draws"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    round_number: Mapped[int] = mapped_column(Integer, unique=True)
    winner_user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("bot_users.id"))
    winner_order_id: Mapped[int] = mapped_column(Integer, ForeignKey("bot_orders.id"))
    prize_name: Mapped[str] = mapped_column(String(128), default="Ваучери Lite (90 алмаз)")
    prize_delivered: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RegistrationChallenge(Base):
    """Short-lived one-time code challenge issued by the separate verification bot."""
    __tablename__ = "bot_registration_challenges"

    challenge_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    otp_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    telegram_user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(24), nullable=True)
    photo_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    expires_at: Mapped[int] = mapped_column(Integer, index=True)
    sent_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    consumed_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
