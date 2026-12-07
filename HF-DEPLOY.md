# TAJ DONATOR — Hugging Face production setup

The Hugging Face Space is the production host for the TAJ DONATOR website,
versioned API, shop Telegram bot and registration/OTP Telegram bot. They use
one Python process and the same PostgreSQL database. The Cloudflare Worker
serves static assets and proxies `/api/v1/*` to this Space.

## Hugging Face Space configuration

Space: `Mahmadmurodov/ff-margedar-bot`

- SDK: Docker
- App port: `7860`
- Start command: Dockerfile runs `python app.py`
- Required persistent database: PostgreSQL via `DATABASE_URL`. The app refuses
  to start without it so user accounts, wallet balances, orders and top-ups
  cannot silently disappear when a Space container restarts.

Add the following under **Space Settings → Variables and secrets**. Put secret
values only there; never commit them to GitHub or expose them in browser code.

### Required secrets

| Name | Purpose |
|---|---|
| `BOT_TOKEN` | Main TAJ DONATOR shop bot token |
| `VERIFICATION_BOT_TOKEN` | Token for @verification_taj_donator_bot |
| `DATABASE_URL` | Persistent PostgreSQL connection URL |
| `ADMIN_USER_IDS` | Comma-separated Telegram numeric IDs allowed to approve/reject wallet top-ups |
| `RECEIVING_CARD_NUMBER` | Receiving card for Dushanbe City top-ups |

### Channel and registration variables

| Name | Value |
|---|---|
| `VERIFICATION_BOT_USERNAME` | `verification_taj_donator_bot` |
| `SHOP_CHANNEL_URL` | `https://t.me/TAJ_DONATOR` |
| `SHOP_CHANNEL_ID` | `@TAJ_DONATOR` |
| `REVIEW_CHANNEL_URL` | `https://t.me/OTZIV_TAJ_DONATOR` |
| `REVIEW_CHANNEL_ID` | `@OTZIV_TAJ_DONATOR` |

Set `ADMIN_CHAT_ID` as well if you want top-up receipts sent to an admin group.
At least one of `ADMIN_USER_IDS` or `ADMIN_CHAT_ID` is required.

### Optional integration secrets

Keep only the credentials for services actually used by your shop:

- `FAZERCARDS_API_KEY`, `FAZERCARDS_API_BASE_URL`, `DELIVERY_PROVIDER`
- `ALIF_SHOP_ID`, `ALIF_SECRET_KEY`, `ALIF_API_BASE_URL`
- `DC_SHOP_ID`, `DC_SECRET_KEY`, `DC_API_BASE_URL`
- `ADSGRAM_TOKEN`, `ADSGRAM_BLOCK_ID`
- `SUPPLIER_API_KEY`, `SUPPLIER_API_BASE_URL`
- `SHOP_IMAGE_FILE_ID`, `SHOP_ANIMATION_FILE_ID`, `WELCOME_ANIMATION_FILE_ID`
- `SUPPORT_TELEGRAM_URL`

For Alif DC wallet links, set `ALIF_DC_RECEIVING_ACCOUNT`; the code has a
fallback value but the production account should be verified by the owner.
For Dushanbe City, `RECEIVING_CARD_NUMBER` must be set. The API returns a clear
error instead of creating a top-up request that cannot be paid.

## Telegram channel permissions

Add the main shop bot as an administrator in both channels:

- `@TAJ_DONATOR`: enable **Post Messages**. Admins publish updates with
  `/postnews Your news text`.
- `@OTZIV_TAJ_DONATOR`: enable **Post Messages**. After a delivered order,
  the bot asks the customer for feedback and publishes the review there.
- The verification bot sends one-time codes to users who open its registration
  deep link; it does not need channel-posting permissions.

At startup, the Space checks both bot tokens and logs whether the shop bot is
an administrator in the configured channels.

## Website features and API

- Telegram registration: `POST /api/v1/auth/registration/start`, then
  `POST /api/v1/auth/registration/verify` with the six-digit code. The API
  creates the same Telegram user in the shop database and sets an HttpOnly,
  Secure signed session cookie.
- Product catalog: `GET /api/v1/products`
- Account and balance: `GET /api/v1/me`
- Wallet top-ups: `GET/POST /api/v1/wallet/topups`
- Payment receipt: `POST /api/v1/wallet/topups/{request_id}/proof`
- Wallet-funded purchase: `POST /api/v1/orders`
- Order history/status: `GET /api/v1/orders` and
  `GET /api/v1/orders/{order_id}`

A top-up receipt is sent to configured admins with approve/reject buttons.
The admin must independently verify the money arrived in the bank account.
Only the admin approval handler credits the wallet; uploading a screenshot
never credits it automatically.

The selected bank and pending payment details are saved, so a customer can
reload the website and continue a pending top-up. Existing databases receive
a safe additive migration for the new bank column.

## Cloudflare Worker

The Worker variable `BOT_API_ORIGIN` must be:

`https://mahmadmurodov-ff-margedar-bot.hf.space`

It proxies only `/api/*`; static storefront files are served from `web/`.
The Hugging Face Space itself also serves the complete site at its root URL.

## Deployment note

GitHub source changes do not automatically update a Hugging Face Space unless
a deploy integration is configured. The GitHub Actions workflow validates the source, then deploys it to the Space.
It uses a deployment-only `HF_TOKEN` stored as a GitHub Actions secret; this is
not an application/runtime credential. All bot tokens, database credentials,
payment details and supplier secrets remain exclusively in Hugging Face Space
secrets.
