/** TAJ DONATOR static storefront and same-origin proxy to the shared Hugging Face server. */
export default {
  async fetch(request, env) {
    const incoming = new URL(request.url);
    const shouldProxy = incoming.pathname === "/health" || incoming.pathname.startsWith("/api/");
    if (shouldProxy) {
      if (!env.BOT_API_ORIGIN) {
        return Response.json({ error: "api_not_configured", message: "BOT_API_ORIGIN is missing from Worker variables." }, { status: 503 });
      }
      let target;
      try {
        target = new URL(env.BOT_API_ORIGIN.replace(/\/$/, "") + incoming.pathname + incoming.search);
      } catch {
        return Response.json({ error: "invalid_api_origin" }, { status: 500 });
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
        return new Response(upstream.body, { status: upstream.status, statusText: upstream.statusText, headers: responseHeaders });
      } catch {
        return Response.json({
          error: "api_upstream_unavailable",
          message: "The Hugging Face API server could not be reached. Check that the Space is running."
        }, { status: 502 });
      }
    }
    return env.ASSETS.fetch(request);
  },
};
