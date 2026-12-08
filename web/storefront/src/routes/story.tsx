import { createFileRoute, Link } from "@tanstack/react-router";
import { X } from "lucide-react";
import { useEffect, useState } from "react";
import { GameMark } from "@/components/game-mark";
import { SiteShell } from "@/components/site-shell";
import { apiGetOrders } from "@/lib/api";
import { t, useLang } from "@/lib/i18n";
import { money, type Order } from "@/lib/orders";

export const Route = createFileRoute("/story")({ component: StoryPage });

function StoryPage() {
  const { lang } = useLang();
  const [orders, setOrders] = useState<Order[]>([]);
  const [open, setOpen] = useState<Order | null>(null);

  useEffect(() => {
    void apiGetOrders().then(setOrders);
  }, []);

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-6">
        <h1 className="font-display text-3xl font-semibold">{t(lang, "storyTitle")}</h1>
        <p className="mt-2 text-sm text-muted">{t(lang, "storyLead")}</p>
        {orders.length === 0 ? (
          <div className="glass-card mt-6 p-6">
            <p className="font-display text-xl font-semibold">{t(lang, "storyEmpty")}</p>
            <p className="mt-2 text-sm text-muted">{t(lang, "storyEmptyLead")}</p>
            <Link
              to="/games"
              search={{ q: "", cat: "all" }}
              className="mt-5 flex min-h-12 items-center justify-center rounded-full bg-gold font-semibold text-ink"
            >
              {t(lang, "catalogCta")}
            </Link>
          </div>
        ) : (
          <>
            <div className="mt-5 flex gap-4 overflow-x-auto pb-2">
              {orders.map((order) => (
                <button key={order.id} type="button" onClick={() => setOpen(order)} className="w-16 shrink-0 text-center">
                  <span className="mx-auto grid size-16 place-items-center rounded-full bg-gold p-1">
                    <span className="grid size-full place-items-center overflow-hidden rounded-full bg-bg">
                      <GameMark slug={order.gameSlug} size="sm" />
                    </span>
                  </span>
                  <span className="mt-2 block truncate text-[11px] font-semibold">{order.gameName.split(" ")[0]}</span>
                </button>
              ))}
            </div>
            <ul className="mt-4 space-y-2">
              {orders.map((order) => (
                <li key={order.id}>
                  <button type="button" onClick={() => setOpen(order)} className="glass-card flex w-full items-center gap-3 p-4 text-left">
                    <GameMark slug={order.gameSlug} size="sm" />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate font-semibold">{order.gameName}</span>
                      <span className="mt-1 block text-xs text-muted">
                        {order.packLabel} · {order.nickname}
                      </span>
                    </span>
                    <span className="text-sm font-semibold tabular-nums text-gold">{money(order.price)} TJS</span>
                  </button>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
      {open ? (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-bg/80 p-4 sm:items-center">
          <div className="glass-card w-full max-w-md p-6">
            <div className="flex items-start justify-between gap-3">
              <GameMark slug={open.gameSlug} />
              <button type="button" onClick={() => setOpen(null)} className="glass-chip grid size-11 place-items-center" aria-label={t(lang, "close")}>
                <X className="size-5" />
              </button>
            </div>
            <h2 className="mt-4 font-display text-2xl font-semibold">{open.id}</h2>
            <p className="mt-2 text-muted">
              {open.gameName} · {open.packLabel}
            </p>
            <p className="mt-1 text-sm text-muted">
              {open.nickname} · {open.playerId}
            </p>
            <p className="mt-3 font-semibold tabular-nums text-gold">
              {money(open.price)} {t(lang, "somoni")}
            </p>
          </div>
        </div>
      ) : null}
    </SiteShell>
  );
}