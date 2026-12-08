import { createFileRoute, Link } from "@tanstack/react-router";
import { Receipt } from "lucide-react";
import { useEffect, useState } from "react";
import { SiteShell } from "@/components/site-shell";
import { apiGetLedger, apiGetOrders } from "@/lib/api";
import { t, useLang } from "@/lib/i18n";
import { money, type Order } from "@/lib/orders";
import type { LedgerRow } from "@/lib/wallet";

export const Route = createFileRoute("/orders")({ component: OrdersPage });

function OrdersPage() {
  const { lang } = useLang();
  const [tab, setTab] = useState<"buys" | "topups">("buys");
  const [orders, setOrders] = useState<Order[]>([]);
  const [rows, setRows] = useState<LedgerRow[]>([]);

  useEffect(() => {
    void apiGetOrders().then(setOrders);
    void apiGetLedger().then((list) => setRows(list.filter((row) => row.amount > 0)));
  }, []);

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-5">
        <div className="flex items-end justify-between gap-3">
          <h1 className="font-display text-3xl font-semibold">{t(lang, "ordersTitle")}</h1>
          <p className="text-sm text-muted">
            {(tab === "buys" ? orders.length : rows.length)} {t(lang, "pieces")}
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
        {tab === "topups" && rows.length === 0 ? <p className="mt-6 text-sm text-muted">{t(lang, "historyEmpty")}</p> : null}
        {tab === "topups" ? (
          <ul className="mt-3 space-y-2">
            {rows.map((row) => (
              <li key={row.id} className="glass-card flex items-center justify-between px-4 py-3 text-sm">
                <span>{row.label}</span>
                <span className="font-semibold tabular-nums text-gold">+{money(row.amount)}</span>
              </li>
            ))}
          </ul>
        ) : null}
      </div>
    </SiteShell>
  );
}