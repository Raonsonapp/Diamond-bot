import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { SiteShell } from "@/components/site-shell";
import { t, useLang } from "@/lib/i18n";
import { money } from "@/lib/orders";
import { apiCancelTopup, apiCreateTopup, apiGetBalance, apiGetLedger, apiGetTopups, apiSubmitTopupProof, type Topup } from "@/lib/api";
import type { LedgerRow } from "@/lib/wallet";

export const Route = createFileRoute("/balance")({ component: BalancePage });
const AMOUNTS = [50, 100, 200, 500] as const;

function BalancePage() {
  const { lang } = useLang();
  const [balance, setBalance] = useState<number | null>(null);
  const [rows, setRows] = useState<LedgerRow[]>([]);
  const [topups, setTopups] = useState<Topup[]>([]);
  const [picked, setPicked] = useState<number>(50);
  const [customAmount, setCustomAmount] = useState("");
  const [bank, setBank] = useState<"dc" | "alif">("dc");
  const [activeTopup, setActiveTopup] = useState<Topup | null>(null);
  const [receipt, setReceipt] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");

  async function refresh() {
    try {
      const [amount, ledger, history] = await Promise.all([apiGetBalance(), apiGetLedger(), apiGetTopups()]);
      setBalance(amount);
      setRows(ledger);
      setTopups(history);
      if (activeTopup) setActiveTopup(history.find((item) => item.request_id === activeTopup.request_id) || activeTopup);
    } catch {
      setBalance(null);
      setRows([]);
      setTopups([]);
    }
  }
  useEffect(() => { void refresh(); }, []);

  async function createRequest() {
    setBusy(true); setNote("");
    try {
      const amount = customAmount.trim() ? Number(customAmount) : picked;
      if (!Number.isInteger(amount) || amount < 10 || amount > 10000) throw new Error("Маблағ бояд аз 10 то 10 000 сомонӣ бошад.");
      const created = await apiCreateTopup(amount, bank);
      setActiveTopup({ request_id: created.request_id, amount_somoni: created.amount_somoni, bank: bank, status: "pending", proof_submitted: false, payment_url: created.payment_url, receiving_card_number: created.receiving_card_number, created_at: new Date().toISOString() });
      setReceipt(null);
      await refresh();
      setNote(created.instructions);
    } catch (error) {
      setNote(error instanceof Error ? error.message : "Хатои пардохт");
    } finally { setBusy(false); }
  }

  async function sendReceipt() {
    if (!activeTopup || !receipt) return;
    setBusy(true); setNote("");
    try {
      await apiSubmitTopupProof(activeTopup.request_id, receipt);
      setNote("Чек ба администратор фиристода шуд. Баланс баъди санҷиши воқеии пардохт пур мешавад.");
      setReceipt(null);
      await refresh();
    } catch (error) {
      setNote(error instanceof Error ? error.message : "Чек фиристода нашуд");
    } finally { setBusy(false); }
  }

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-5">
        <h1 className="font-display text-3xl font-semibold">{t(lang, "balanceTitle")}</h1>
        <section className="glass-card relative mt-4 overflow-hidden p-5">
          <div className="pointer-events-none absolute -right-8 -top-12 size-44 rounded-full bg-emerald-400/10 blur-3xl" />
          <p className="relative text-sm text-muted">{t(lang, "yourBalance")}</p>
          <p className="relative mt-2 font-display text-4xl font-semibold tabular-nums">{balance === null ? "—" : `${money(balance)} TJS`}</p>
          <p className="relative mt-3 text-xs text-muted">TAJ DONATOR · WALLET</p>
        </section>

        <section className="glass-card mt-4 p-4">
          <h2 className="font-display text-xl font-semibold">{t(lang, "pickAmount")}</h2>
          <div className="mt-3 grid grid-cols-4 gap-2">
            {AMOUNTS.map((value) => <button key={value} type="button" onClick={() => { setPicked(value); setCustomAmount(""); }} className={`glass-chip min-h-12 rounded-xl font-semibold ${picked === value && !customAmount ? "border-gold bg-gold/15 text-gold" : ""}`}>{value} TJS</button>)}
          </div>
          <label htmlFor="custom-topup-amount" className="mt-4 block text-sm font-semibold">Ё маблағи дилхоҳро ворид кун (10–10 000 TJS)</label>
          <input id="custom-topup-amount" type="number" min="10" max="10000" step="1" inputMode="numeric" value={customAmount} onChange={(event) => setCustomAmount(event.target.value)} placeholder="Масалан: 110 ё 240" className="glass-chip mt-2 min-h-12 w-full rounded-xl px-4" />
          <p className="mt-4 text-sm font-semibold">{t(lang, "payWith")}</p>
          <div className="mt-2 grid grid-cols-2 gap-2">
            <button type="button" onClick={() => setBank("dc")} className={`glass-chip min-h-12 rounded-xl font-semibold ${bank === "dc" ? "border-gold bg-gold/15 text-gold" : ""}`}>Душанбе Сити</button>
            <button type="button" onClick={() => setBank("alif")} className={`glass-chip min-h-12 rounded-xl font-semibold ${bank === "alif" ? "border-gold bg-gold/15 text-gold" : ""}`}>Алиф Мобайл</button>
          </div>
          <button type="button" disabled={busy} onClick={() => void createRequest()} className="mt-4 min-h-12 w-full rounded-full bg-gold font-bold text-ink disabled:opacity-50">{busy ? "Лаҳза…" : "Сохтани дархости пардохт"}</button>
        </section>

        {activeTopup ? <section className="glass-card mt-4 p-4">
          <h2 className="font-semibold">Пардохт #{activeTopup.request_id}</h2>
          <p className="mt-2 text-sm text-muted">Маблағ: <strong className="text-fg">{money(activeTopup.amount_somoni)} TJS</strong></p>
          {activeTopup.receiving_card_number ? <p className="mt-2 break-all text-sm">Корти қабул: <strong>{activeTopup.receiving_card_number}</strong></p> : null}
          {activeTopup.payment_url ? <a className="mt-3 flex min-h-11 items-center justify-center rounded-full bg-gold font-semibold text-ink" href={activeTopup.payment_url} target="_blank" rel="noreferrer">Гузаштан ба пардохт</a> : null}
          <p className="mt-3 text-xs text-muted">Пас аз гузаронидани маблағ, расидро бор кун. Баланс танҳо баъди санҷиши админ зиёд мешавад.</p>
          <input className="mt-3 block w-full text-sm" type="file" accept="image/jpeg,image/png,image/webp,application/pdf" onChange={(event) => setReceipt(event.target.files?.[0] || null)} />
          <button type="button" disabled={busy || !receipt || activeTopup.proof_submitted} onClick={() => void sendReceipt()} className="mt-3 min-h-11 w-full rounded-full bg-emerald-500 font-semibold text-black disabled:opacity-50">{activeTopup.proof_submitted ? "Чек фиристода шудааст" : busy ? "Фиристода мешавад…" : "Фиристодани чек ба админ"}</button>
        </section> : null}

        {note ? <p className="glass-card mt-3 whitespace-pre-line p-4 text-sm">{note}</p> : null}
        <h2 className="mt-8 font-display text-2xl font-semibold">{t(lang, "historyTitle")}</h2>
        {rows.length === 0 ? <p className="mt-3 text-sm text-muted">{t(lang, "historyEmpty")}</p> : <ul className="mt-3 space-y-2">{rows.map((row) => <li key={row.id} className="glass-card flex items-center justify-between gap-3 px-4 py-3"><span className="text-sm">{row.label}</span><span className={`font-semibold tabular-nums ${row.amount < 0 ? "text-danger" : "text-gold"}`}>{row.amount > 0 ? "+" : ""}{money(row.amount)} TJS</span></li>)}</ul>}
        <h2 className="mt-8 font-display text-2xl font-semibold">Дархостҳои пардохт</h2>
        <ul className="mt-3 space-y-2">{topups.map((row) => <li key={row.request_id} className="glass-card flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-sm"><span>#{row.request_id} · {money(row.amount_somoni)} TJS</span><span className="text-muted">{row.status === "pending" ? (row.proof_submitted ? "Дар санҷиш" : "Интизор") : row.status === "cancelled" ? "Бекор шуд" : row.status}</span>{row.status === "pending" && !row.proof_submitted ? <button type="button" disabled={busy} onClick={async () => { if (!window.confirm(`Дархости #${row.request_id} бекор карда шавад?`)) return; setBusy(true); try { await apiCancelTopup(row.request_id); setNote("Дархост бекор карда шуд."); if (activeTopup?.request_id === row.request_id) setActiveTopup(null); await refresh(); } catch (error) { setNote(error instanceof Error ? error.message : "Бекоркунӣ иҷро нашуд"); } finally { setBusy(false); } }} className="rounded-full border border-red-400/40 px-3 py-1.5 text-xs text-red-300 disabled:opacity-50">Бекор кардан</button> : null}</li>)}</ul>
      </div>
    </SiteShell>
  );
}
