# TAJ DONATOR website deployment

The repository now contains the static storefront in `web/` and a Cloudflare
Worker entrypoint in `worker.js`. The existing Python Telegram bot remains
unchanged and continues to use its current server/database configuration.

## Cloudflare Workers deployment

For the Git-connected Worker project:

- Repository: `Raonsonapp/Diamond-bot`
- Production branch: `main`
- Root directory: `/` (repository root)
- Build command: leave empty
- Deploy command: `npx wrangler deploy`
- Preview command: leave empty

Cloudflare reads `wrangler.jsonc`, serves static files from `web/`, and deploys
the Worker named `taj-donator`.

## Important current scope

This is the first public storefront/landing page. It does not yet accept website
payments, create website orders, or provide web account login. Do not advertise
those functions as active. The existing bot API currently authenticates customer
requests with per-customer Telegram API keys; a secure website customer
authentication/session flow and server-side API integration must be implemented
before enabling purchases from the website.

Do not put `BOT_TOKEN`, `DATABASE_URL`, supplier keys, or customer API secrets
in browser JavaScript or static files. Keep them in server-side environment
secrets only.
