import { createFileRoute, Link } from "@tanstack/react-router";
import { Receipt } from "lucide-react";
import { useEffect, useState } from "react";
import { SiteShell } from "@/components/site-shell";
import { apiGetOrders, apiGetTopups, type Topup } from "@/lib/api";
import { t, useLang } from "@/lib/i18n";
import { money, type Order } from "@/lib/orders";

export const Route = createFileRoute("/orders")({ component: OrdersPage });

function OrdersPage() {
  const { lang } = useLang();
  const [tab, setTab] = useState<"buys" | "topups">("buys");
  const [orders, setOrders] = useState<Order[]>([]);
  const [topups, setTopups] = useState<Topup[]>([]);

  useEffect(() => {
    void apiGetOrders().then(setOrders);
    void apiGetTopups().then(setTopups).catch(() => setTopups([]));
  }, []);

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-5">
        <div className="flex items-end justify-between gap-3">
          <h1 className="font-display text-3xl font-semibold">{t(lang, "ordersTitle")}</h1>
          <p className="text-sm text-muted">
            {(tab === "buys" ? orders.length : topups.length)} {t(lang, "pieces")}
          </p>
        </div>
        <div className="glass-card mt-4 grid grid-cols-2 p-1">
          <button
            type="button"
            onClick={() => setTab("buys")}
            className={`min-h-11 rounded-full text-sm font-semibold ${tab === "buys" ? "bg-raised" : "text-muted"}`}
          >
            {t(lang, "tabBuys")}
          </button>
          <button
            type="button"
            onClick={() => setTab("topups")}
            className={`min-h-11 rounded-full text-sm font-semibold ${tab === "topups" ? "bg-raised" : "text-muted"}`}
          >
            {t(lang, "tabTopups")}
          </button>
        </div>
        {tab === "buys" && orders.length === 0 ? (
          <div className="glass-card mt-4 px-5 py-10 text-center">
            <span className="mx-auto grid size-14 place-items-center rounded-full bg-raised text-gold">
              <Receipt className="size-6" />
            </span>
            <p className="mt-4 font-semibold">{t(lang, "noBuys")}</p>
            <p className="mt-1 text-sm text-muted">{t(lang, "storyEmptyLead")}</p>
            <Link to="/games" search={{ q: "", cat: "all" }} className="mt-5 inline-flex min-h-12 items-center rounded-full bg-gold px-6 font-semibold text-ink">
              {t(lang, "tabShop")}
            </Link>
          </div>
        ) : null}
        {tab === "buys" ? (
          <ul className="mt-3 space-y-2">
            {orders.map((order) => (
              <li key={order.id} className="glass-card p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="font-semibold">{order.gameName}</p>
                    <p className="mt-1 text-xs text-muted">
                      {order.packLabel} · {order.nickname}
                    </p>
                  </div>
                  <p className="font-semibold tabular-nums text-gold">{money(order.price)} TJS</p>
                </div>
                <Link to="/games/$slug" params={{ slug: order.gameSlug }} className="mt-3 inline-flex text-sm font-semibold text-gold">
                  {t(lang, "openGame")}
                </Link>
              </li>
            ))}
          </ul>
        ) : null}
        {tab === "topups" && topups.length === 0 ? <p className="mt-6 text-sm text-muted">{t(lang, "historyEmpty")}</p> : null}
        {tab === "topups" ? (
          <ul className="mt-3 space-y-2">
            {topups.map((item) => (
              <li key={item.request_id} className="glass-card flex items-center justify-between gap-3 px-4 py-3 text-sm">
                <div className="min-w-0">
                  <p className="font-semibold">#{item.request_id} · {item.bank === "dc" ? "Душанбе Сити" : "Алиф Мобайл"}</p>
                  <p className="mt-1 text-xs text-muted">{item.created_at ? new Date(item.created_at).toLocaleString(lang === "tg" ? "tg-TJ" : lang === "ru" ? "ru-RU" : "en-US") : "—"} · {item.proof_submitted ? "Чек фиристода шуд" : "Чек пешниҳод нашудааст"}</p>
                </div>
                <div className="shrink-0 text-right">
                  <p className="font-semibold tabular-nums text-gold">{money(item.amount_somoni)} TJS</p>
                  <p className={`mt-1 text-xs ${item.status === "approved" ? "text-emerald-300" : item.status === "rejected" ? "text-danger" : "text-muted"}`}>{item.status === "approved" ? "Тасдиқ шуд" : item.status === "rejected" ? "Рад шуд" : "Интизор"}</p>
                </div>
              </li>
            ))}
          </ul>
        ) : null}
      </div>
    </SiteShell>
  );
}