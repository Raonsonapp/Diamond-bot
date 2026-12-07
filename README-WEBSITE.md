# TAJ DONATOR website

The Cloudflare Worker serves the static storefront from `web/` and proxies
`/health` plus same-origin `/api/v1/*` requests to the shared Hugging Face
server: `https://mahmadmurodov-tajikshop.hf.space`.

The website API, shop bot and registration bot must use the same persistent
PostgreSQL database and the existing Hugging Face secrets. Do not copy secrets
into GitHub or browser JavaScript.

## API flows

- `POST /api/v1/auth/registration/start` and `POST /api/v1/auth/registration/verify`: Telegram OTP registration.
- `GET /api/v1/products`: live catalog.
- `GET /api/v1/me`: authenticated Telegram identity and wallet balance.
- `GET /api/v1/wallet/topups`: customer's top-up history.
- `POST /api/v1/wallet/topups`: create a manual bank top-up request.
- `POST /api/v1/wallet/topups/{request_id}/proof`: send a receipt to configured admins.
- `POST /api/v1/orders`: wallet-funded order.
- `GET /api/v1/orders` and `GET /api/v1/orders/{order_id}`: own order history/status.

A top-up receipt does not credit a wallet automatically. An admin must verify
the actual payment and approve the request.

## Telegram channels

- News: https://t.me/TAJ_DONATOR
- Customer reviews: https://t.me/OTZIV_TAJ_DONATOR

The bot posts admin-authored news with `/postnews` and posts delivered-order
review announcements to the review channel. The bot must be an administrator
with Post Messages permission in both channels.

## Deployment

Set Cloudflare Worker variable `BOT_API_ORIGIN` to
`https://mahmadmurodov-tajikshop.hf.space`, then redeploy the Worker.
The Hugging Face server must expose `/health` and the `/api/v1/*` routes.
