import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { SiteShell } from "@/components/site-shell";
import { t, useLang } from "@/lib/i18n";
import { money, type PayMethod } from "@/lib/orders";
import type { LedgerRow } from "@/lib/wallet";

export const Route = createFileRoute("/balance")({ component: BalancePage });

const AMOUNTS = [50, 100, 200, 500];
const METHODS: PayMethod[] = ["alif", "eskhata", "dcity", "spitamen"];

function BalancePage() {
  const { lang } = useLang();
  const [balance, setBalance] = useState<number | null>(null);
  const [rows, setRows] = useState<LedgerRow[]>([]);
  const [picked, setPicked] = useState<number | null>(null);
  const [custom, setCustom] = useState("");
  const [method, setMethod] = useState<PayMethod>("alif");
  const [note, setNote] = useState("");

  async function refresh() {
    try {
      const res = await fetch("https://mahmadmurodov-ff-margedar-bot.hf.space/api/v1/me", { credentials: "include" });
      if (!res.ok) {
        setBalance(null);
        setRows([]);
        return;
      }
      const data = (await res.json()) as { wallet_balance_somoni?: number };
      setBalance(Number(data.wallet_balance_somoni ?? 0));
      setRows([]);
    } catch {
      setBalance(null);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-5">
        <h1 className="font-display text-3xl font-semibold">{t(lang, "balanceTitle")}</h1>
        <section className="relative mt-4 overflow-hidden rounded-[1.75rem] bg-gold p-5 text-ink">
          <div className="pointer-events-none absolute -right-6 -top-8 size-32 rounded-full bg-white/25" />
          <p className="text-sm font-semibold">{t(lang, "yourBalance")}</p>
          <p className="mt-1 font-display text-4xl font-semibold tabular-nums">{balance === null ? "—" : `${money(balance)} TJS`}</p>
        </section>
        <p className="mt-5 text-xs font-semibold tracking-wide text-muted">{t(lang, "pickAmount")}</p>
        <div className="glass-card mt-2 grid grid-cols-4 overflow-hidden">
          {AMOUNTS.map((value) => (
            <button
              key={value}
              type="button"
              onClick={() => {
                setPicked(value);
                setCustom("");
                setNote("");
              }}
              className={`min-h-12 text-sm font-semibold tabular-nums ${picked === value ? "bg-gold text-ink" : ""}`}
            >
              {value}
            </button>
          ))}
        </div>
        <label className="mt-3 block" htmlFor="custom-amount">
          <span className="sr-only">{t(lang, "customAmount")}</span>
          <input
            id="custom-amount"
            inputMode="numeric"
            value={custom}
            placeholder={t(lang, "customAmount")}
            onChange={(event) => {
              setCustom(event.target.value.replace(/[^\d]/g, ""));
              setPicked(null);
              setNote("");
            }}
            className="glass-chip min-h-12 w-full bg-transparent px-4 text-sm"
          />
        </label>
        <p className="mt-2 text-xs text-muted">{t(lang, "minAmount")}</p>
        <p className="mt-5 text-xs font-semibold tracking-wide text-muted">{t(lang, "payWith")}</p>
        <div className="mt-2 space-y-2">
          {METHODS.map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => setMethod(item)}
              className={`glass-card flex min-h-14 w-full items-center justify-between px-4 text-left text-sm font-semibold ${
                method === item ? "shadow-card-hover" : ""
              }`}
            >
              {t(lang, item)}
              <span className={`size-4 rounded-full border-2 ${method === item ? "border-gold bg-gold" : "border-line"}`} />
            </button>
          ))}
        </div>
        {note ? <p className="mt-3 text-sm text-danger">{note}</p> : null}
        <a
          href="https://t.me/FF_MARGEDAR_BOT"
          target="_blank"
          rel="noreferrer"
          className="mt-4 flex min-h-12 w-full items-center justify-center rounded-full bg-gold font-semibold text-ink"
        >
          {t(lang, "openBot")}
        </a>
        <a
          href="https://mahmadmurodov-ff-margedar-bot.hf.space"
          target="_blank"
          rel="noreferrer"
          className="mt-3 flex min-h-12 w-full items-center justify-center rounded-full bg-raised font-semibold"
        >
          {t(lang, "botServer")}
        </a>
        <p className="mt-3 text-center text-xs text-muted">{t(lang, "realOrder")}</p>
        <h2 className="mt-8 font-display text-2xl font-semibold">{t(lang, "historyTitle")}</h2>
        {rows.length === 0 ? <p className="mt-3 text-sm text-muted">{t(lang, "historyEmpty")}</p> : null}
        <ul className="mt-3 space-y-2">
          {rows.map((row) => (
            <li key={row.id} className="glass-card flex items-center justify-between gap-3 px-4 py-3">
              <span className="text-sm">{row.label}</span>
              <span className={`tabular-nums font-semibold ${row.amount < 0 ? "text-danger" : "text-gold"}`}>
                {row.amount > 0 ? "+" : ""}
                {money(row.amount)}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </SiteShell>
  );
}