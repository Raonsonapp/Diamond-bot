import { createServerFn } from "@tanstack/react-start";

export type ReviewItem = { name: string; text: string };

const FALLBACK: ReviewItem[] = [
  { name: "E Ehson", text: "100 фоиза омад" },
  { name: "Raonson Official", text: "Бехтарин" },
];

let reviewCache: { at: number; items: ReviewItem[] } | null = null;

function clean(html: string): string {
  return html
    .replace(/<br\s*\/?>/gi, " ")
    .replace(/<[^>]+>/g, "")
    .replace(/&nbsp;/g, " ")
    .replace(/&/g, "&")
    .replace(/&#(\d+);/g, (_, code: string) => String.fromCodePoint(Number(code)))
    .replace(/\s+/g, " ")
    .trim();
}

function hasWords(text: string): boolean {
  return /[A-Za-zА-Яа-яЁёӢӣӮӯҒғҚқҲҳ]{3,}/.test(text);
}

export const loadReviews = createServerFn({ method: "GET" }).handler(async () => {
  if (reviewCache && Date.now() - reviewCache.at < 10 * 60 * 1000) return reviewCache.items;
  try {
    const res = await fetch("https://t.me/s/OTZIV_TAJ_DONATOR", {
      headers: { "User-Agent": "Mozilla/5.0" },
    });
    if (!res.ok) return FALLBACK;
    const html = await res.text();
    const items: ReviewItem[] = [];
    const blocks = html.split("tgme_widget_message_wrap").slice(1);
    for (const block of blocks) {
      const nameMatch = block.match(/tgme_widget_message_owner_name[\s\S]*?<a[^>]*>([\s\S]*?)<\/a>/);
      const textMatch = block.match(/tgme_widget_message_text[^>]*>([\s\S]*?)<\/div>/);
      if (!textMatch) continue;
      const text = clean(textMatch[1] ?? "").slice(0, 160);
      if (!hasWords(text)) continue;
      const name = clean(nameMatch?.[1] ?? "TAJ").slice(0, 32) || "TAJ";
      items.push({ name, text });
      if (items.length >= 6) break;
    }
    const next = items.length > 0 ? items : FALLBACK;
    reviewCache = { at: Date.now(), items: next };
    return next;
  } catch {
    return FALLBACK;
  }
});

type Turn = { role: "user" | "assistant"; content: string };

export const askShop = createServerFn({ method: "POST" })
  .validator((input: { messages: Turn[] }) => {
    const messages = Array.isArray(input?.messages) ? input.messages.slice(-6) : [];
    return {
      messages: messages
        .filter((row) => row && (row.role === "user" || row.role === "assistant") && typeof row.content === "string")
        .map((row) => ({ role: row.role, content: row.content.slice(0, 400) })),
    };
  })
  .handler(async ({ data }) => {
    const last = data.messages.filter((row) => row.role === "user").at(-1);
    if (!last || last.content.trim().length < 2) return { ok: false as const, error: "short" };
    const apiKey = process.env.XAI_API_KEY;
    if (!apiKey) return { ok: false as const, error: "down" };
    const res = await fetch("https://api.x.ai/v1/chat/completions", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${apiKey}` },
      body: JSON.stringify({
        model: "grok-4.5",
        max_tokens: 180,
        messages: [
          {
            role: "system",
            content:
              "You are the TAJ DONATOR helper for a family-friendly game top-up shop. Reply in the same language as the user (Tajik, Russian, English, or Uzbek), in 2-4 short sentences. Facts: this preview does not charge a bank card. The real server is the Hugging Face space https://mahmadmurodov-ff-margedar-bot.hf.space . If that space shows a runtime error about a PostgreSQL bot lock, tell the user to Restart the Space and stop any other copy of the bot (including Render). Real orders and wallet are only after Telegram login on that server or in the bot https://t.me/FF_MARGEDAR_BOT . Channel https://t.me/TAJ_DONATOR . Reviews https://t.me/OTZIV_TAJ_DONATOR . Instagram https://www.instagram.com/taj.donator . Never ask for a password, card, or SMS code. If the question is not about this shop, the bot, orders, or games, politely refuse. Stay appropriate for children.",
          },
          ...data.messages,
        ],
      }),
    });
    if (!res.ok) return { ok: false as const, error: "down" };
    const body = (await res.json()) as { choices?: { message?: { content?: string } }[] };
    const text = body.choices?.[0]?.message?.content?.trim() ?? "";
    if (!text) return { ok: false as const, error: "down" };
    return { ok: true as const, text };
  });
