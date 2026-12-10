import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { BadgeCheck, CircleHelp, CreditCard, Gamepad2, Gem, Gift, LayoutGrid, LifeBuoy, Search, ShoppingCart, Trophy } from "lucide-react";
import { useState, type FormEvent } from "react";
import { GameMark } from "@/components/game-mark";
import { SiteShell } from "@/components/site-shell";
import { fromPrice, type Game } from "@/lib/catalog";
import { useLiveGames } from "@/lib/live-catalog";
import { t, useLang } from "@/lib/i18n";
import { money } from "@/lib/orders";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "TAJ DONATOR — Хариди донат ва хизматҳои рақамӣ дар Тоҷикистон" },
      {
        name: "description",
        content:
          "TAJ DONATOR — мағозаи онлайн барои хариди донати Free Fire, PUBG, Mobile Legends ва дигар хизматҳои рақамӣ дар Тоҷикистон. Фармоиш, баланс ва дастгирӣ дар як ҷо.",
      },
      { name: "robots", content: "index, follow, max-image-preview:large" },
      { property: "og:type", content: "website" },
      { property: "og:site_name", content: "TAJ DONATOR" },
      { property: "og:title", content: "TAJ DONATOR — Мағозаи хизматҳои рақамӣ" },
      {
        property: "og:description",
        content: "Донати бозиҳо ва хизматҳои рақамӣ дар Тоҷикистон.",
      },
      { property: "og:url", content: "https://taj-donator-storefront.vercel.app/" },
      {
        property: "og:image",
        content: "https://taj-donator-storefront.vercel.app/og.jpg",
      },
      { name: "twitter:card", content: "summary_large_image" },
    ],
    links: [
      {
        rel: "canonical",
        href: "https://taj-donator-storefront.vercel.app/",
      },
    ],
  }),
  component: Home,
});

const RAIL = ["freefire", "ffid", "pubg", "mlbb", "telegram", "telegram-premium", "standoff", "brawl", "codm"];

function Home() {
  const { lang } = useLang();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [bonus, setBonus] = useState(false);
  const games = useLiveGames();
  const bySlug = (slug: string): Game | undefined => games.find((game) => game.slug === slug);
  const rail = RAIL.map(bySlug).filter((game) => game != null);
  const featured = bySlug("freefire") ?? games[0]!;
  const packs = featured.packs.filter((pack) => (pack.kind ?? "gem") === "gem").slice(0, 4);

  function onSearch(event: FormEvent) {
    event.preventDefault();
    void navigate({ to: "/games", search: { q: query.trim(), cat: "all" } });
  }

  const circles = [
    { to: "/games" as const, icon: LayoutGrid, label: t(lang, "all") },
    { to: "/balance" as const, icon: CreditCard, label: t(lang, "payChip") },
    { to: "/orders" as const, icon: BadgeCheck, label: t(lang, "proof") },
    { to: "/how" as const, icon: CircleHelp, label: t(lang, "openHow") },
  ];

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-3">
        <form onSubmit={onSearch} className="relative">
          <label className="sr-only" htmlFor="q">
            {t(lang, "search")}
          </label>
          <Search className="pointer-events-none absolute top-1/2 left-4 size-5 -translate-y-1/2 text-muted" />
          <input
            id="q"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={t(lang, "searchPh")}
            className="min-h-12 w-full rounded-full bg-surface pr-4 pl-11 text-sm shadow-card"
          />
        </form>

        <div className="mt-4 flex justify-between gap-2 overflow-x-auto pb-1">
          {circles.map((item) => (
            <Link key={item.label} to={item.to} search={item.to === "/games" ? { q: "", cat: "all" } : undefined} className="w-[4.5rem] shrink-0 text-center">
              <span className="glass-mark mx-auto grid size-16 place-items-center rounded-full text-gold">
                <item.icon className="size-7" />
              </span>
              <span className="mt-2 block truncate text-xs font-semibold">{item.label}</span>
            </Link>
          ))}
          <Link to="/" className="w-[4.5rem] shrink-0 text-center">
            <img src="/logo.png" alt="" className="mx-auto size-16 rounded-full object-cover shadow-card" />
            <span className="mt-2 block truncate text-xs font-semibold">TAJ</span>
          </Link>
        </div>

        <div className="mt-4 flex gap-3 overflow-x-auto pb-1">
          {rail.map((game) => (
            <Link key={game.slug} to="/games/$slug" params={{ slug: game.slug }} className="w-[4.5rem] shrink-0 text-center">
              <GameMark slug={game.slug} />
              <span className="mt-2 block truncate text-xs font-semibold">{game.slug === "freefire" ? "Free Fire" : game.slug === "telegram-premium" ? "Telegram Premium" : game.name.split(" ")[0]}</span>
            </Link>
          ))}
        </div>

        <Link to="/games/$slug" params={{ slug: featured.slug }} className="press relative mt-4 block min-h-56 overflow-hidden rounded-[1.5rem] bg-surface p-4 shadow-card">
          {featured.slug === "freefire" ? (
            <img src="https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Banner_Free_Fire.png" alt="" className="absolute inset-0 size-full object-cover opacity-100" />
          ) : null}
          <span className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg/35 via-bg/10 to-transparent" />
          <span className="relative flex items-center gap-3">
            <GameMark slug={featured.slug} size="lg" />
            <span>
              <span className="block font-display text-2xl font-semibold">{featured.name}</span>
              <span className="mt-1 block text-sm text-muted">
                {t(lang, "idOnly")} · {t(lang, "eta")}
              </span>
            </span>
          </span>
          <span className="relative mt-4 flex items-center gap-2">
            <span className="rounded-full bg-bg/70 px-3 py-2 text-xs font-semibold">
              {t(lang, "from")} {money(fromPrice(featured))} TJS
            </span>
            <span className="inline-flex min-h-11 items-center rounded-full bg-gold px-5 text-sm font-semibold text-ink">{t(lang, "stepBuy")}</span>
          </span>
        </Link>

        <div className="mt-3 flex items-center gap-3 rounded-[1.5rem] bg-gold p-4 text-ink">
          <Gift className="size-8 shrink-0" />
          <div className="min-w-0 flex-1">
            <p className="font-semibold leading-tight">{t(lang, "promoTitle")}</p>
            <p className="mt-1 text-xs leading-snug opacity-80">{t(lang, "promoLead")}</p>
          </div>
          <button type="button" onClick={() => setBonus(true)} className="press shrink-0 rounded-full bg-surface px-4 py-2 text-sm font-semibold text-fg">
            {bonus ? t(lang, "copied") : t(lang, "promoCta")}
          </button>
        </div>

        <div className="mt-6 flex items-end justify-between">
          <h2 className="font-display text-xl font-semibold">{t(lang, "popular")}</h2>
          <span className="text-sm text-muted">{rail.length}</span>
        </div>
        <div className="mt-3 grid grid-cols-3 gap-2">
          {rail.slice(0, 6).map((game) => (
            <Link key={game.slug} to="/games/$slug" params={{ slug: game.slug }} className="press flex flex-col items-center rounded-[1.35rem] bg-surface px-2 py-3 text-center shadow-card">
              <GameMark slug={game.slug} size="sm" />
              <span className="mt-2 w-full truncate text-xs font-semibold">{game.name}</span>
              <span className="mt-2 rounded-full bg-gold px-2 py-1 text-xs font-semibold text-ink">
                {t(lang, "from")} {money(fromPrice(game))}
              </span>
            </Link>
          ))}
        </div>

        <Link to="/games" search={{ q: "", cat: "all" }} className="glass-card mt-3 flex items-center gap-3 p-3">
          <span className="flex -space-x-2">
            {rail.slice(0, 3).map((game) => (
              <GameMark key={game.slug} slug={game.slug} size="sm" />
            ))}
          </span>
          <span className="min-w-0 flex-1">
            <span className="block font-semibold">{t(lang, "otherGames")}</span>
            <span className="block truncate text-xs text-muted">
              {games.length} · {games.slice(6, 9).map((game) => game.name).join(", ")}
            </span>
          </span>
        </Link>

        <Link to="/ff-settings" className="glass-card mt-3 flex items-center gap-3 p-4"><span className="grid size-11 place-items-center rounded-xl bg-gold/15 text-gold"><Gamepad2 className="size-5" /></span><span className="min-w-0 flex-1"><span className="block font-semibold">Танзимоти Free Fire</span><span className="block text-xs text-muted">Телефон, графика ва иҷроиш</span></span><span className="text-sm text-muted">Кушодан →</span></Link>
        <div className="mt-3 grid grid-cols-3 gap-2 text-center">
          <Link to="/games" search={{ q: "", cat: "all" }} className="glass-card px-2 py-4 text-xs font-semibold">
            <Trophy className="mx-auto mb-2 size-6 text-gold" />
            {t(lang, "popular")}
          </Link>
          <Link to="/profile" className="glass-card px-2 py-4 text-xs font-semibold">
            <Gift className="mx-auto mb-2 size-6 text-gold" />
            {t(lang, "coupons")}
          </Link>
          <Link to="/support" className="glass-card px-2 py-4 text-xs font-semibold">
            <LifeBuoy className="mx-auto mb-2 size-6 text-gold" />
            {t(lang, "openSupport")}
          </Link>
        </div>

        <div className="mt-6 flex items-center gap-2">
          <Gem className="size-5 text-gold" />
          <h2 className="font-display text-xl font-semibold">{featured.name}</h2>
          <span className="ml-auto text-sm text-muted">
            {packs.length} {t(lang, "pieces")}
          </span>
        </div>
        <div className="mt-3 grid grid-cols-2 gap-2">
          {packs.map((pack) => (
            <Link key={pack.id} to="/games/$slug" params={{ slug: featured.slug }} className="press relative overflow-hidden rounded-[1.35rem] bg-surface p-4 shadow-card">
              <span className="pointer-events-none absolute -right-4 -top-6 size-20 rounded-full bg-gold/15" />
              {pack.tag ? (
                <span className="absolute top-3 right-3 rounded-md bg-danger px-2 py-0.5 text-xs font-bold text-ink">
                  {pack.tag === "best" ? t(lang, "deal") : t(lang, "hit")}
                </span>
              ) : null}
              <Gem className="size-7 text-gold" />
              <span className="mt-3 block font-display text-3xl font-semibold tabular-nums">{pack.amount}</span>
              <span className="text-xs text-muted">{t(lang, "filterGem")}</span>
              <span className="mt-4 flex items-center justify-between">
                <span className="font-semibold tabular-nums">{money(pack.price)} TJS</span>
                <span className="grid size-10 place-items-center rounded-full bg-gold text-ink">
                  <ShoppingCart className="size-4" />
                </span>
              </span>
            </Link>
          ))}
        </div>
      </div>
    </SiteShell>
  );
}
