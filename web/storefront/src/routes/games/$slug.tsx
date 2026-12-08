import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowLeft, BadgeCheck, Clock3, Headphones, ShieldCheck } from "lucide-react";
import { Checkout } from "@/components/checkout";
import { GameMark } from "@/components/game-mark";
import { SiteShell } from "@/components/site-shell";
import { gameBlurb, gameHow, getGame } from "@/lib/catalog";
import { useLiveGames } from "@/lib/live-catalog";
import { t, useLang } from "@/lib/i18n";

export const Route = createFileRoute("/games/$slug")({
  component: GamePage,
});

function GamePage() {
  const { slug } = Route.useParams();
  const { lang } = useLang();
  const base = getGame(slug);
  const live = useLiveGames();
  const game = live.find((item) => item.slug === slug) ?? base;

  if (!game) {
    return (
      <SiteShell>
        <div className="mx-auto max-w-3xl px-4 py-16">
          <h1 className="font-display text-3xl font-semibold">{t(lang, "notFound")}</h1>
          <Link to="/games" search={{ q: "", cat: "all" }} className="mt-6 inline-flex text-gold">
            {t(lang, "toCatalog")}
          </Link>
        </div>
      </SiteShell>
    );
  }

  const pills = [
    { icon: Clock3, label: t(lang, "eta") },
    { icon: ShieldCheck, label: t(lang, "idOnly") },
    { icon: BadgeCheck, label: t(lang, "guarantee") },
  ];

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-4">
        <div className="flex items-center gap-3">
          <Link
            to="/games"
            search={{ q: "", cat: "all" }}
            aria-label={t(lang, "back")}
            className="grid size-11 shrink-0 place-items-center rounded-full bg-raised"
          >
            <ArrowLeft className="size-5" />
          </Link>
          <h1 className="min-w-0 flex-1 truncate text-center font-display text-lg font-semibold">{t(lang, "gamesTitle")}</h1>
          <Link to="/balance" className="glass-chip flex min-h-11 shrink-0 items-center gap-2 rounded-full px-3 text-sm font-semibold">
            {t(lang, "tabBalance")}
            <span className="grid size-7 place-items-center rounded-full bg-gold text-ink">+</span>
          </Link>
        </div>

        <section className="glass-card relative mt-4 min-h-56 overflow-hidden p-5">
          {game.slug === "freefire" ? (
            <img src="https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Banner_Free_Fire.png" alt="" className="absolute inset-0 size-full object-cover opacity-55" />
          ) : null}
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg/95 via-bg/65 to-bg/20" />
          <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(135deg,rgba(53,229,139,0.20),transparent_58%)]" />
          <div className="relative flex items-center gap-4">
            <GameMark slug={game.slug} />
            <div className="min-w-0">
              <h2 className="font-display text-2xl font-semibold">{game.name}</h2>
              <p className="mt-1 text-sm text-muted">{gameBlurb(game, lang)}</p>
            </div>
          </div>
          <ul className="relative mt-4 flex gap-2 overflow-x-auto">
            {pills.map((pill) => (
              <li key={pill.label} className="flex shrink-0 items-center gap-2 rounded-full bg-bg/50 px-3 py-2 text-xs font-semibold">
                <pill.icon className="size-3.5 text-gold" />
                {pill.label}
              </li>
            ))}
          </ul>
          <details className="relative mt-3 text-xs text-muted">
            <summary className="cursor-pointer font-semibold text-fg">{t(lang, "idHint")}</summary>
            <p className="mt-2">{gameHow(game, lang)}</p>
          </details>
        </section>

        <Checkout game={game} />
        <h2 className="mt-8 font-display text-2xl font-semibold">{t(lang, "reviewTitle")}</h2>
        <div className="mt-3 flex gap-3 overflow-x-auto">
          {[0, 1].map((item) => (
            <article key={item} className="glass-card w-64 shrink-0 p-4">
              <p className="text-sm font-semibold text-gold">★★★★★</p>
              <p className="mt-2 text-sm">{t(lang, "reviewSample")}</p>
              <p className="mt-3 text-xs text-muted">{t(lang, "sample")}</p>
            </article>
          ))}
        </div>
        <h2 className="mt-8 font-display text-2xl font-semibold">{t(lang, "whyTitle")}</h2>
        <div className="mt-3 grid grid-cols-2 gap-2">
          {[
            { icon: Clock3, title: t(lang, "eta"), text: t(lang, "idOnly") },
            { icon: ShieldCheck, title: t(lang, "guarantee"), text: t(lang, "idOnly") },
            { icon: Headphones, title: t(lang, "openSupport"), text: t(lang, "hours") },
            { icon: BadgeCheck, title: t(lang, "proof"), text: t(lang, "sample") },
          ].map((item) => (
            <div key={item.title} className="glass-card p-4 text-center">
              <item.icon className="mx-auto size-7 text-gold" />
              <p className="mt-2 font-semibold">{item.title}</p>
              <p className="mt-1 text-xs text-muted">{item.text}</p>
            </div>
          ))}
        </div>
      </div>
    </SiteShell>
  );
}