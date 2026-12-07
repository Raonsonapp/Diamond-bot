---
title: TAJ DONATOR
emoji: 💎
colorFrom: yellow
colorTo: orange
sdk: docker
app_port: 7860
pinned: false
---

# TAJ DONATOR — Website + Telegram shop API

This Hugging Face Space runs the TAJ DONATOR website, versioned HTTP API and
both Telegram bots in one container. The storefront files are served from
`/web`; `/api/v1/*` uses the same database and order/wallet services as the
Telegram shop bot.

## Required Space secrets

Configure these in Space Settings → Variables and secrets:

- `BOT_TOKEN` — main TAJ DONATOR shop bot token.
- `VERIFICATION_BOT_TOKEN` — separate @verification_taj_donator_bot token.
- `VERIFICATION_BOT_USERNAME` — verification_taj_donator_bot.
- `DATABASE_URL` — persistent PostgreSQL URL (recommended for production).
- `ADMIN_USER_IDS` — Telegram numeric IDs of admins, comma-separated.
- `ADMIN_CHAT_ID` — optional admin group/chat ID.
- `RECEIVING_CARD_NUMBER` — receiving card used for manual wallet top-ups.
- `ALIF_DC_RECEIVING_ACCOUNT` — if using the existing Alif deep link.
- `SHOP_CHANNEL_URL` — https://t.me/TAJ_DONATOR.
- `REVIEW_CHANNEL_ID` — @OTZIV_TAJ_DONATOR.
- `REVIEW_CHANNEL_URL` — https://t.me/OTZIV_TAJ_DONATOR.

Keep every bot token, database password and supplier key in Space secrets only.
Never put them in GitHub source files or website JavaScript.

## HTTP API

- `GET /health` — Space health check.
- `POST /api/v1/auth/registration/start` and `POST /api/v1/auth/registration/verify` — Telegram OTP registration.
- `GET /api/v1/products` — live server catalog.
- `GET /api/v1/me` — authenticated wallet balance and Telegram identity.
- `POST /api/v1/wallet/topups` — create a manual top-up request.
- `POST /api/v1/wallet/topups/{id}/proof` — submit a payment receipt to admins.
- `GET /api/v1/wallet/topups` — own top-up history.
- `POST /api/v1/orders` — wallet-paid order with idempotency protection.
- `GET /api/v1/orders` and `GET /api/v1/orders/{id}` — own order history/status.

Top-ups are credited only after an admin independently verifies the real bank
deposit in the receiving account. A receipt image alone never credits a wallet.
Product delivery uses the existing supplier configuration and fulfillment
pipeline; manual delivery remains available when no supplier is configured.

## Public website

The website is served by this Space at its `/ ` route. A custom-domain
Cloudflare Worker can optionally proxy `/api/*` to this Space, but the
backend itself is hosted here and does not depend on Render.
