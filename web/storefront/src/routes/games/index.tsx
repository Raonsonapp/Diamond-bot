import { createFileRoute, Link } from "@tanstack/react-router";
import { GameMark } from "@/components/game-mark";
import { SiteShell } from "@/components/site-shell";
import { gameBlurb, CATEGORIES, fromPrice, type Category } from "@/lib/catalog";
import { useLiveGames } from "@/lib/live-catalog";
import { catLabel, t, useLang } from "@/lib/i18n";
import { money } from "@/lib/orders";

type GamesSearch = { q: string; cat: string };

export const Route = createFileRoute("/games/")({
  head: () => ({
    meta: [
      { title: "Каталоги бозиҳо — TAJ DONATOR | Донати Free Fire ва PUBG дар Тоҷикистон" },
      { name: "description", content: "Каталоги бозиҳо дар TAJ DONATOR: Free Fire, PUBG Mobile, Mobile Legends ва дигар бозиҳо. Нархҳо бо сомонӣ ва роҳнамои пур кардани ID." },
      { name: "robots", content: "index, follow, max-image-preview:large" },
      { property: "og:title", content: "Каталоги бозиҳо — TAJ DONATOR" },
      { property: "og:description", content: "Free Fire, PUBG Mobile, Mobile Legends ва дигар бозиҳо дар Тоҷикистон." },
      { property: "og:url", content: "https://taj-donator-storefront.vercel.app/games" },
      { property: "og:type", content: "website" },
    ],
    links: [{ rel: "canonical", href: "https://taj-donator-storefront.vercel.app/games" }],
  }),
  validateSearch: (search: Record<string, unknown>): GamesSearch => ({
    q: typeof search.q === "string" ? search.q : "",
    cat: typeof search.cat === "string" ? search.cat : "all",
  }),
  component: CatalogPage,
});

function CatalogPage() {
  const { lang } = useLang();
  const { q, cat } = Route.useSearch();
  const query = q.trim().toLowerCase();
  const live = useLiveGames();
  const games = live.filter((game) => {
    const catOk = cat === "all" || game.category === cat;
    const text = `${game.name} ${game.blurbTg} ${game.blurbRu}`.toLowerCase();
    return catOk && (!query || text.includes(query));
  });

  const tabs = ["all", ...CATEGORIES];

  return (
    <SiteShell>
      <div className="mx-auto max-w-6xl px-4 py-10">
        <h1 className="font-display text-4xl font-semibold">{t(lang, "gamesTitle")}</h1>
        <p className="mt-3 max-w-xl text-muted">{t(lang, "gamesLead")}</p>
        <div className="mt-6 flex gap-2 overflow-x-auto pb-2">
          {tabs.map((item) => {
            const active = cat === item;
            return (
              <Link
                key={item}
                to="/games"
                search={{ q, cat: item }}
                className={`shrink-0 rounded-full px-4 py-2 text-sm font-semibold ${
                  active ? "bg-gold text-ink" : "bg-raised text-fg"
                }`}
              >
                {catLabel(lang, item as Category | "all")}
              </Link>
            );
          })}
        </div>
        {games.length === 0 ? (
          <p className="mt-10 text-muted">{t(lang, "empty")}</p>
        ) : (
          <div className="mt-6 grid gap-3 sm:grid-cols-2">
            {games.map((game) => (
              <Link
                key={game.slug}
                to="/games/$slug"
                params={{ slug: game.slug }}
                className="glass-card flex items-center gap-4 p-4 transition-shadow hover:shadow-card-hover"
              >
                <GameMark slug={game.slug} />
                <span className="min-w-0 flex-1">
                  <span className="flex items-center justify-between gap-3">
                    <span className="truncate font-semibold">{game.name}</span>
                    <span className="shrink-0 text-xs text-muted">{catLabel(lang, game.category)}</span>
                  </span>
                  <span className="mt-1 block text-sm text-muted">{gameBlurb(game, lang)}</span>
                  <span className="mt-2 block text-sm tabular-nums text-gold">
                    {t(lang, "from")} {money(fromPrice(game))} {t(lang, "somoni")}
                  </span>
                </span>
              </Link>
            ))}
          </div>
        )}
      </div>
    </SiteShell>
  );
}
