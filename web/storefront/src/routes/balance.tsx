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
        <section className="relative mt-4 overflow-hidden rounded-[1.75rem] border border-emerald-300/20 bg-gradient-to-br from-emerald-400/15 via-emerald-950/60 to-slate-950/80 p-5 text-fg shadow-[0_18px_50px_rgba(0,0,0,.28)] backdrop-blur-2xl">
          <div className="pointer-events-none absolute -right-8 -top-12 size-48 rounded-full bg-emerald-400/15 blur-2xl" />
          <div className="pointer-events-none absolute -bottom-14 right-10 size-40 rounded-full border border-emerald-200/10 bg-white/[0.035] backdrop-blur-xl" />
          <div className="relative flex items-center justify-between gap-3">
            <div>
              <p className="text-sm font-semibold text-emerald-50/80">{t(lang, "yourBalance")}</p>
              <p className="mt-2 font-display text-4xl font-semibold tabular-nums tracking-tight">{balance === null ? "—" : `${money(balance)} TJS`}</p>
            </div>
            <span className="grid size-14 shrink-0 place-items-center rounded-2xl border border-emerald-200/20 bg-emerald-300/10 text-emerald-300 shadow-inner backdrop-blur-xl">
              <svg viewBox="0 0 24 24" className="size-7" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H20v14H5.5A2.5 2.5 0 0 1 3 16.5z"/><path d="M3 8h17M16 13h4"/><path d="M6 5V4a1 1 0 0 1 1-1h10"/></svg>
            </span>
          </div>
          <p className="relative mt-3 text-xs text-emerald-100/55">TAJ DONATOR · WALLET</p>
        </section>
        <p className="mt-5 text-xs font-semibold tracking-wide text-muted">{t(lang, "pickAmount")}</p>
        <div className="glass-chip mt-2 grid grid-cols-4 overflow-hidden p-1">
          {AMOUNTS.map((value) => (
            <button
              key={value}
              type="button"
              onClick={() => {
                setPicked(value);
                setCustom("");
                setNote("");
              }}
              className={`min-h-12 text-sm font-semibold tabular-nums ${picked === value ? "rounded-full bg-emerald-400/20 text-emerald-300 shadow-inner ring-1 ring-emerald-300/35" : "rounded-full text-fg"}`}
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
            className="glass-chip min-h-12 w-full bg-white/[0.025] px-4 text-sm placeholder:text-muted/70"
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
                method === item ? "border-emerald-300/30 bg-emerald-400/[0.08] shadow-card-hover" : "border-white/[0.06] bg-white/[0.025]"
              }`}
            >
              {t(lang, item)}
              <span className={`size-4 rounded-full border-2 ${method === item ? "border-emerald-300 bg-emerald-300 shadow-[0_0_12px_rgba(53,229,139,.4)]" : "border-muted/50"}`} />
            </button>
          ))}
        </div>
        {note ? <p className="mt-3 text-sm text-danger">{note}</p> : null}
        <a
          href="https://t.me/FF_MARGEDAR_BOT"
          target="_blank"
          rel="noreferrer"
          className="mt-4 flex min-h-12 w-full items-center justify-center rounded-full border border-emerald-200/25 bg-emerald-400/15 font-semibold text-emerald-200 shadow-[0_8px_24px_rgba(20,180,100,.12)] backdrop-blur-xl"
        >
          {t(lang, "openBot")}
        </a>
        <a
          href="https://mahmadmurodov-ff-margedar-bot.hf.space"
          target="_blank"
          rel="noreferrer"
          className="glass-chip mt-3 flex min-h-12 w-full items-center justify-center font-semibold"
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