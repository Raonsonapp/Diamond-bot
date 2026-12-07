---
title: TAJ DONATOR
emoji: 💎
colorFrom: yellow
colorTo: orange
sdk: gradio
sdk_version: 6.33.0
app_file: app.py
python_version: "3.12"
pinned: false
---

# TAJ DONATOR — ZeroGPU + website + API + Telegram bots

This Space uses the **Gradio SDK**, which is required by Hugging Face ZeroGPU.
The app does not request GPU compute: ZeroGPU is the selected hosting tier,
while the storefront, database API and Telegram bot workers are CPU/network tasks.

## Runtime architecture

- Gradio Server (FastAPI) serves the complete website on port 7860.
- Existing aiohttp wallet/registration API runs privately on 127.0.0.1:7861.
- Same-origin /api/* and /health requests are proxied to that private API.
- The shop bot and registration OTP bot run as supervised asyncio tasks.
- The same PostgreSQL database stores accounts, balances, products and orders.
- Cloudflare Worker serves static storefront assets and proxies /api/* and /health to this Space.

## Required Hugging Face Space secrets

Set these in **Settings → Variables and secrets**. Never put secret values in GitHub or frontend code.

| Secret | Purpose |
|---|---|
| BOT_TOKEN | Main TAJ DONATOR shop bot token |
| VERIFICATION_BOT_TOKEN | Token for @verification_taj_donator_bot |
| DATABASE_URL | Persistent PostgreSQL URL (Supabase or compatible) |
| ADMIN_USER_IDS | Admin Telegram numeric IDs, comma-separated |
| RECEIVING_CARD_NUMBER | Receiving card for manual wallet top-ups |

At least one of ADMIN_USER_IDS or ADMIN_CHAT_ID must be configured.
The app also uses the default channel variables below; override them only if needed:

- VERIFICATION_BOT_USERNAME=verification_taj_donator_bot
- SHOP_CHANNEL_URL=https://t.me/TAJ_DONATOR
- SHOP_CHANNEL_ID=@TAJ_DONATOR
- REVIEW_CHANNEL_URL=https://t.me/OTZIV_TAJ_DONATOR
- REVIEW_CHANNEL_ID=@OTZIV_TAJ_DONATOR

Optional delivery/payment integrations remain disabled until their own provider credentials and product mappings are configured. A customer screenshot is not automatic proof of payment: admins must verify incoming funds before approving a wallet top-up.

## API routes

- GET /health
- POST /api/v1/auth/registration/start
- POST /api/v1/auth/registration/verify
- GET /api/v1/products
- GET /api/v1/me
- GET/POST /api/v1/wallet/topups
- POST /api/v1/wallet/topups/{request_id}/proof
- POST /api/v1/orders
- GET /api/v1/orders
- GET /api/v1/orders/{order_id}

Registration sends a six-digit one-time code through the verification bot.
The signed session cookie is HttpOnly and Secure.

## GitHub Actions deployment

Repository: Raonsonapp/Diamond-bot  
Space: Mahmadmurodov/ff-margedar-bot

Add a Hugging Face **Write** token as GitHub Actions secret HF_TOKEN.
The deployment workflow validates the source, then uploads it to the Space.
The keepalive workflow requests /health every ten minutes. It may wake a
sleeping Space, but cannot guarantee uninterrupted uptime or override
Hugging Face scheduling, quota, or maintenance policies.

Keep **ZeroGPU** selected in Space Settings → Hardware. Do not select CPU Basic.
