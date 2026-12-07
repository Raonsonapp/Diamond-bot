/** TAJ DONATOR static storefront + same-origin proxy to the production Hugging Face API. */
export default {
  async fetch(request, env) {
    const incoming = new URL(request.url);
    const shouldProxy = incoming.pathname === "/health" || incoming.pathname === "/api" || incoming.pathname.startsWith("/api/");
    if (!shouldProxy) return env.ASSETS.fetch(request);
    const apiOrigin = env.BOT_API_ORIGIN || "https://mahmadmurodov-ff-margedar-bot.hf.space";
    if (!apiOrigin) {
      return Response.json({ error: "api_not_configured", message: "Cloudflare Worker variable BOT_API_ORIGIN is not set." }, { status: 503 });
    }
    let target;
    try {
      const origin = new URL(apiOrigin);
      if (origin.protocol !== "https:") throw new Error("HTTPS required");
      target = new URL(origin.origin + incoming.pathname + incoming.search);
    } catch {
      return Response.json({ error: "invalid_api_origin", message: "BOT_API_ORIGIN must be a valid HTTPS origin." }, { status: 500 });
    }
    const headers = new Headers(request.headers);
    headers.set("X-Forwarded-Host", incoming.host);
    headers.set("X-Forwarded-Proto", incoming.protocol.slice(0, -1));
    headers.delete("host");
    try {
      const upstream = await fetch(new Request(target, {
        method: request.method,
        headers,
        body: ["GET", "HEAD"].includes(request.method) ? undefined : request.body,
        redirect: "manual"
      }));
      const responseHeaders = new Headers(upstream.headers);
      responseHeaders.set("Cache-Control", "no-store");
      responseHeaders.set("X-TAJ-API-Upstream", "huggingface");
      return new Response(upstream.body, { status: upstream.status, statusText: upstream.statusText, headers: responseHeaders });
    } catch {
      return Response.json({ error: "api_upstream_unavailable", message: "Hugging Face Space дастнорас аст. Ҳолати Space ва CPU Basic hardware-ро санҷед." }, { status: 502 });
    }
  },
};
