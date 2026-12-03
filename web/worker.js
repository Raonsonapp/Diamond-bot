/**
 * TAJ DONATOR: static assets + same-origin API proxy to the existing Python bot.
 * Configure BOT_API_ORIGIN in Cloudflare Worker Variables with the HTTPS
 * origin of the existing bot service, e.g. https://your-bot-host.example.
 */
export default {
  async fetch(request, env) {
    const incoming = new URL(request.url);
    if (incoming.pathname.startsWith("/api/")) {
      if (!env.BOT_API_ORIGIN) {
        return Response.json({ error: "api_not_configured", message: "Set BOT_API_ORIGIN to the existing Telegram bot server URL." }, { status: 503 });
      }
      const target = new URL(env.BOT_API_ORIGIN.replace(/\/$/, "") + incoming.pathname + incoming.search);
      const headers = new Headers(request.headers);
      headers.set("X-Forwarded-Host", incoming.host);
      headers.delete("host");
      return fetch(new Request(target, {
        method: request.method,
        headers,
        body: ["GET", "HEAD"].includes(request.method) ? undefined : request.body,
        redirect: "manual"
      }));
    }
    return env.ASSETS.fetch(request);
  },
};
