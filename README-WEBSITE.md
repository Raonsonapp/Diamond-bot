# TAJ DONATOR website

The production storefront is served by the Cloudflare Worker from `web/`.
The Worker proxies same-origin `/api/v1/*` requests to the existing Python
Telegram bot service. The bot database, Telegram bot, product records, wallet
ledger, supplier delivery and order fulfillment remain the source of truth.

## Deploy

Cloudflare Worker settings:

- Repository: `Raonsonapp/Diamond-bot`
- Production branch: `main`
- Root directory: `/`
- Build command: leave empty
- Deploy command: `npx wrangler deploy`
- Static assets: `./web` (configured in `wrangler.jsonc`)

The Worker variable `BOT_API_ORIGIN` is configured in `wrangler.jsonc` and
must point to the existing bot API service. Do not put bot tokens, database
credentials, supplier credentials or customer API keys in browser files.

## Website API integration

The storefront uses the existing server endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/telegram` | Verify Telegram Login Widget payload and set signed HTTP-only session cookie |
| POST | `/api/v1/auth/logout` | Clear website session |
| GET | `/api/v1/me` | Read the signed-in user's Telegram ID and server wallet balance |
| GET | `/api/v1/products` | Read active server catalog (public storefront data) |
| POST | `/api/v1/orders` | Create a wallet-paid order with `Idempotency-Key` |
| GET | `/api/v1/orders` | Read the signed-in user's order history |
| GET | `/api/v1/orders/{order_id}` | Read an owned order's current delivery status |

Product names, quantities and prices are never hardcoded in the storefront.
The product endpoint is public so visitors can browse the real catalog before
signing in. Balance and order endpoints continue to require a valid signed
website session or a customer bearer key.

## Payments and top-ups

Website purchases debit the server wallet atomically with the order and ledger
entry. The server validates the active product, recipient format, current price,
wallet balance and idempotency key. Fulfillment starts through the existing
Telegram bot/supplier flow after the transaction commits.

Wallet top-ups currently continue through `@FF_MARGEDAR_BOT`, where the
existing manual bank-transfer receipt and admin confirmation process runs.
There is no public website top-up endpoint or fully integrated Alif/DC merchant
checkout endpoint in the current backend. Do not advertise direct card checkout
on the website until a real payment provider integration is implemented and
verified.

## Telegram Login setup

In `@BotFather`, run `/setdomain` for `@FF_MARGEDAR_BOT` and configure the
exact production Worker domain:

`taj-donator.ehsonmahmadmurodov.workers.dev`

The website session is signed server-side using the existing bot token and is
set as an HTTP-only, Secure, SameSite=Lax cookie. The browser never receives
the bot token.

## Important notes

- The website uses the Grok ZIP's storefront visual direction, page structure,
  responsive card layout and interaction patterns.
- Grok's original local demo wallet, hardcoded sample prices and local-only
  order persistence are intentionally not used for real purchases.
- The existing Python backend, database, bot, supplier mapping and order
  fulfillment remain unchanged except that the active product catalog can be
  read publicly.
- Test Telegram Login, real product loading, wallet purchase, fulfillment and
  order-status refresh on the deployed Worker before announcing the website as
  fully live.
