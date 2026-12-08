import { createServerFn } from "@tanstack/react-start";
import { useEffect, useState } from "react";
import { GAMES, type Game, type Pack } from "@/lib/catalog";

const ORIGIN = "https://mahmadmurodov-ff-margedar-bot.hf.space";

export type LiveProduct = {
  id: number;
  name: string;
  category: string;
  quantity: number;
  price_somoni: number;
};

const SLUG_CATEGORY: Record<string, string> = {
  freefire: "diamonds",
  ffid: "ff_indonesia",
  pubg: "pubg_mobile",
  telegram: "telegram",
  "telegram-premium": "telegram_premium",
};

function kindOf(name: string): Pack["kind"] {
  const text = name.toLowerCase();
  if (text.includes("level")) return "level";
  if (text.includes("ваучер") || text.includes("voucher")) return "voucher";
  if (text.includes("premium") || text.includes("prime") || text.includes("pass")) return "pass";
  return "gem";
}

function toPack(product: LiveProduct, unit: string): Pack {
  const kind = kindOf(product.name);
  return {
    id: `srv-${product.id}`,
    amount: product.quantity > 0 ? product.quantity : 1,
    unit: kind === "gem" ? unit : product.name,
    price: product.price_somoni,
    kind,
  };
}

export function mergeLive(products: LiveProduct[]): Game[] {
  const merged = GAMES.map((game) => {
    const category = SLUG_CATEGORY[game.slug];
    if (!category) return game;
    const rows = products.filter((product) => product.category === category);
    if (rows.length === 0) return game;
    const unit = game.slug === "telegram" || game.slug === "telegram-premium" ? "Premium" : game.slug === "pubg" ? "UC" : "алмос";
    const packs = rows.map((product) => toPack(product, unit));
    const popular = packs[Math.min(1, packs.length - 1)];
    if (popular) popular.tag = "popular";
    return { ...game, packs };
  });
  const premiumRows = products.filter((product) => product.category === "telegram_premium");
  if (premiumRows.length > 0) {
    const telegram = GAMES.find((game) => game.slug === "telegram");
    if (telegram) {
      const packs = premiumRows.map((product) => toPack(product, "Premium"));
      if (packs[1]) packs[1].tag = "popular";
      merged.push({
        ...telegram,
        slug: "telegram-premium",
        name: "Telegram Premium",
        blurbTg: "Обунаи Telegram Premium.",
        blurbRu: "Подписка Telegram Premium.",
        howTg: "ID-и Telegram-ро ворид кунед.",
        howRu: "Введите Telegram ID.",
        packs,
      });
    }
  }
  return merged;
}

export const loadLiveProducts = createServerFn({ method: "GET" }).handler(async () => {
  const res = await fetch(`${ORIGIN}/api/v1/products`);
  if (!res.ok) return [] as LiveProduct[];
  const body = (await res.json()) as { products?: LiveProduct[] };
  return Array.isArray(body.products) ? body.products : [];
});

export function useLiveGames(): Game[] {
  const [games, setGames] = useState(GAMES);
  useEffect(() => {
    void loadLiveProducts()
      .then((rows) => {
        if (rows.length > 0) setGames(mergeLive(rows));
      })
      .catch(() => undefined);
  }, []);
  return games;
}
