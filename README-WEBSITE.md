# TAJ DONATOR website

The public storefront can be served by the Cloudflare Worker from `web/`.
The Worker proxies same-origin `/api/v1/*` requests to the Hugging Face Space
`https://mahmadmurodov-tajikshop.hf.space`. The same Hugging Face
container serves the website directly at its root URL as well.

The Hugging Face Space runs the Python API, Telegram shop bot and verification
bot in one process. The website API, bot database, product catalog, wallet
ledger, order fulfillment and supplier delivery share the same database.

## Deployment

- Hugging Face Space: `Shared Hugging Face Space: mahmadmurodov-tajikshop`
- Space SDK: Docker, app port `7860`
- GitHub Actions workflow: `.github/workflows/deploy-hf.yml`
- Required GitHub Actions secret: `HF_TOKEN`
- Optional Cloudflare Worker: root `wrangler.jsonc`, with `BOT_API_ORIGIN`
  pointing at the Hugging Face Space URL.

## Website API

- `POST /api/v1/auth/registration/start` and `POST /api/v1/auth/registration/verify`: Telegram OTP registration.
- `GET /api/v1/products`: live catalog from the bot database.
- `GET /api/v1/me`: authenticated Telegram identity and wallet balance.
- `GET /api/v1/wallet/topups`: customer's top-up history.
- `POST /api/v1/wallet/topups`: create a manual bank top-up request.
- `POST /api/v1/wallet/topups/{request_id}/proof`: send a receipt file to configured admins.
- `POST /api/v1/orders`: wallet-funded order, atomically debited with idempotency.
- `GET /api/v1/orders` and `GET /api/v1/orders/{order_id}`: own order history/status.

Top-ups are credited only after an admin independently verifies the bank deposit.
The receipt image itself never credits a wallet. Product delivery continues
through the existing bot fulfillment and supplier configuration.

## Telegram channels

- News: https://t.me/TAJ_DONATOR
- Customer reviews: https://t.me/OTZIV_TAJ_DONATOR

The shop bot must be an administrator in both channels. It needs permission to
post messages in the reviews channel for automatic delivered-order review
announcements. The website and bot display links to both official channels.

## Security

Keep `BOT_TOKEN`, `VERIFICATION_BOT_TOKEN`, `DATABASE_URL`, payment details,
and supplier credentials in Hugging Face Space secrets only. Never commit
secrets or expose customer API keys in browser JavaScript.
