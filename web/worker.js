/**
 * TAJ DONATOR edge gateway.
 * Public storefront is rendered by the production Vercel deployment.
 * Existing bot API remains on its current Hugging Face service.
 */
const STOREFRONT_ORIGIN = "https://taj-donator-storefront.vercel.app";

export default {
  async fetch(request, env) {
    const incoming = new URL(request.url);

    // Keep the existing bot/API service intact behind the same public hostname.
    if (incoming.pathname.startsWith("/api/")) {
      if (!env.BOT_API_ORIGIN) {
        return Response.json(
          { error: "api_not_configured", message: "Set BOT_API_ORIGIN to the existing Telegram bot server URL." },
          { status: 503 }
        );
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

    // Proxy all storefront routes to Vercel, preserving path, query and method.
    const target = new URL(incoming.pathname + incoming.search, STOREFRONT_ORIGIN);
    const headers = new Headers(request.headers);
    headers.set("X-Forwarded-Host", incoming.host);
    headers.set("X-Forwarded-Proto", incoming.protocol.slice(0, -1));
    headers.delete("host");
    return fetch(new Request(target, {
      method: request.method,
      headers,
      body: ["GET", "HEAD"].includes(request.method) ? undefined : request.body,
      redirect: "manual"
    }));
  },
};
