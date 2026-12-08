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
  .validator((input: { messages: Turn[]; lang?: "tg" | "ru" | "en" | "uz" }) => {
    const messages = Array.isArray(input?.messages) ? input.messages.slice(-6) : [];
    return {
      lang: input.lang === "tg" || input.lang === "ru" || input.lang === "en" || input.lang === "uz" ? input.lang : "tg",
      messages: messages
        .filter((row) => row && (row.role === "user" || row.role === "assistant") && typeof row.content === "string")
        .map((row) => ({ role: row.role, content: row.content.slice(0, 400) })),
    };
  })
  .handler(async ({ data }) => {
    const last = data.messages.filter((row) => row.role === "user").at(-1);
    if (!last || last.content.trim().length < 2) return { ok: false as const, error: "short" };
    const languageNames = { tg: "Tajik (Cyrillic)", ru: "Russian", en: "English", uz: "Uzbek" } as const;
    const system = `You are the TAJ DONATOR shop assistant. The selected interface language is ${languageNames[data.lang]}. Always reply in that selected language unless the user explicitly asks to switch. For Tajik, use natural Tajik Cyrillic, not Russian. For Uzbek, use natural Uzbek Latin. Reply briefly and clearly. Help with Free Fire, PUBG, Mobile Legends, Telegram Stars/Premium, top-ups, orders and balance. Explain: open Balance, choose an amount and payment method, then follow official payment instructions; never claim payment is completed unless confirmed. To donate: choose a game, select a package, enter player ID, check nickname, and follow checkout. Never ask for passwords, bank-card numbers, or SMS codes. Demo balance is not proof of real payment. Official bot: https://t.me/FF_MARGEDAR_BOT . Channel: https://t.me/TAJ_DONATOR . If unrelated, politely say you can only help with TAJ DONATOR. Keep replies child-safe.`;
    const geminiKey = process.env.GEMINI_API_KEY;
    if (geminiKey) {
      const res = await fetch("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent", {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-goog-api-key": geminiKey },
        body: JSON.stringify({
          systemInstruction: { parts: [{ text: system }] },
          contents: data.messages.map((row) => ({ role: row.role === "assistant" ? "model" : "user", parts: [{ text: row.content }] })),
          generationConfig: { maxOutputTokens: 220, temperature: 0.35 },
        }),
      });
      if (res.ok) {
        const body = (await res.json()) as { candidates?: { content?: { parts?: { text?: string }[] } }[] };
        const answer = body.candidates?.[0]?.content?.parts?.map((part) => part.text ?? "").join("").trim() ?? "";
        if (answer) return { ok: true as const, text: answer };
      }
    }
    const xaiKey = process.env.XAI_API_KEY;
    if (xaiKey) {
      const res = await fetch("https://api.x.ai/v1/chat/completions", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${xaiKey}` },
        body: JSON.stringify({ model: "grok-4.5", max_tokens: 220, messages: [{ role: "system", content: system }, ...data.messages] }),
      });
      if (res.ok) {
        const body = (await res.json()) as { choices?: { message?: { content?: string } }[] };
        const answer = body.choices?.[0]?.message?.content?.trim() ?? "";
        if (answer) return { ok: true as const, text: answer };
      }
    }
    const q = last.content.toLowerCase();
    const lang = data.lang;
    const faq = [
      { keys: ["баланс", "balance", "баланс", "пур", "пополн", "top up"], tg: "Барои пур кардани баланс ба саҳифаи «Баланс» гузаред, маблағро интихоб кунед ва усули пардохтро бинед. Пардохти воқеиро танҳо баъди тасдиқи расмӣ ҳисоб кунед.", ru: "Откройте «Баланс», выберите сумму и способ оплаты. Считайте пополнение завершённым только после официального подтверждения.", en: "Open Balance, choose an amount and payment method. Treat it as paid only after official confirmation.", uz: "Balans bo‘limini oching, summani va to‘lov usulini tanlang. Faqat rasmiy tasdiqdan keyin to‘langan deb hisoblang." },
      { keys: ["донат", "free fire", "pubg", "бозӣ", "game", "купить", "харид"], tg: "Бозиро интихоб кунед, пакетро кушоед, ID-и бозигарро ворид карда никнеймро санҷед. Баъд қадамҳои фармоишро иҷро кунед; парол лозим нест.", ru: "Выберите игру и пакет, введите ID игрока и проверьте ник. Затем следуйте шагам заказа; пароль не нужен.", en: "Choose a game and package, enter the player ID, and verify the nickname. Then follow checkout; no password is needed.", uz: "O‘yin va paketni tanlang, player ID kiriting va nikni tekshiring. Keyin buyurtma bosqichlarini bajaring; parol kerak emas." },
      { keys: ["telegram premium", "premium", "stars", "старс", "стар"], tg: "Дар бахши Telegram маҳсулоти Stars ва Premium-ро интихоб кунед, агар онҳо дар каталог нишон дода шаванд. Барои фармоиш ID-и Telegram лозим мешавад.", ru: "В разделе Telegram выберите Stars или Premium, если товар доступен в каталоге. Для заказа понадобится Telegram ID.", en: "Choose Stars or Premium in the Telegram section if the item is listed. A Telegram ID is needed for the order.", uz: "Telegram bo‘limida mavjud bo‘lsa Stars yoki Premium ni tanlang. Buyurtma uchun Telegram ID kerak." },
    ];
    const match = faq.find((item) => item.keys.some((key) => q.includes(key)));
    if (match) return { ok: true as const, text: match[lang] };
    return { ok: true as const, text: lang === "ru" ? "Я помогу с донатом, балансом, заказами и играми TAJ DONATOR. Напишите, что именно хотите сделать." : lang === "en" ? "I can help with TAJ DONATOR top-ups, balance, orders, and games. Tell me what you want to do." : lang === "uz" ? "TAJ DONATOR donatlari, balans, buyurtmalar va o‘yinlar bo‘yicha yordam beraman. Nima qilmoqchisiz?" : "Ман дар масъалаи донат, баланс, фармоишҳо ва бозиҳои TAJ DONATOR ёрӣ медиҳам. Саволатонро мушаххас нависед." };
  });
