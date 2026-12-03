/**
 * TAJ DONATOR Worker: static storefront + same-origin API proxy to the
 * existing Python Telegram bot. Set BOT_API_ORIGIN in Worker Variables to
 * the HTTPS origin of the existing bot service (no trailing slash).
 */
export default {
  async fetch(request, env) {
    const incoming = new URL(request.url);
    if (incoming.pathname.startsWith("/api/")) {
      if (!env.BOT_API_ORIGIN) {
        return Response.json({ error: "api_not_configured", message: "BOT_API_ORIGIN must point to the existing Telegram bot server." }, { status: 503 });
      }
      const origin = env.BOT_API_ORIGIN.replace(/\/$/, "");
      const target = new URL(origin + incoming.pathname + incoming.search);
      const headers = new Headers(request.headers);
      headers.set("X-Forwarded-Host", incoming.host);
      headers.delete("host");
      const proxied = new Request(target, { method: request.method, headers, body: ["GET", "HEAD"].includes(request.method) ? undefined : request.body, redirect: "manual" });
      return fetch(proxied);
    }
    return env.ASSETS.fetch(request);
  },
};
