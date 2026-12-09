import { createFileRoute, Link } from "@tanstack/react-router";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { SiteShell } from "@/components/site-shell";
import { API_BASE } from "@/lib/api";

export const Route = createFileRoute("/admin")({ component: AdminPage });

type Product = { id: number; name: string; category: string; quantity: number; price_somoni: number; active: boolean };
type AdminData = {
  stats: { users: number; products: number; orders: number; pending_topups?: number };
  products: Product[];
  orders: Array<{ id: number; user_id: number; product_id: number; recipient: string; amount_somoni: number; status: string; created_at: string | null }>;
  topups: Array<{ id: number; user_id: number; amount_somoni: number; bank: string; proof_submitted: boolean; created_at: string | null }>;
};
type AdminTab = "receipts" | "orders" | "packages" | "stats";

async function adminApi<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const response = await fetch(`${API_BASE}/api/v1/admin${path}`, { ...init, headers, credentials: "include", cache: "no-store" });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "request_failed");
  return data as T;
}

function AdminPage() {
  const [phone, setPhone] = useState("");
  const [pin, setPin] = useState("");
  const [data, setData] = useState<AdminData | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState<AdminTab>("receipts");

  const load = useCallback(async (): Promise<boolean> => {
    try { setData(await adminApi<AdminData>("/overview")); return true; }
    catch { setData(null); return false; }
  }, []);

  useEffect(() => {
    let active = true;
    if (sessionStorage.getItem("td-admin-logout-manual") === "1") return () => { active = false; };
    void adminApi("/session", { method: "POST", body: "{}" }).then(() => load()).catch(() => { if (active) setData(null); });
    return () => { active = false; };
  }, [load]);

  async function login(event: FormEvent) {
    event.preventDefault(); setBusy(true); setMessage("");
    try {
      await adminApi("/login", { method: "POST", body: JSON.stringify({ phone, pin }) });
      sessionStorage.removeItem("td-admin-logout-manual");
      const loaded = await load();
      if (!loaded) throw new Error("Сессияи админ кушода нашуд. Танзимоти серверро санҷед.");
      setMessage("Воридшавӣ бомуваффақият.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Хатои воридшавӣ");
    } finally { setBusy(false); }
  }

  async function saveProduct(product: Product) {
    setBusy(true); setMessage("");
    try {
      await adminApi(`/products/${product.id}`, { method: "PATCH", body: JSON.stringify({ price_somoni: product.price_somoni, active: product.active }) });
      setMessage(`Маҳсулоти #${product.id} нав шуд.`);
      await load();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Нарх нигоҳ дошта нашуд");
    } finally { setBusy(false); }
  }

  async function topupAction(id: number, action: "approve" | "reject") {
    if (action === "approve" && !window.confirm("Оё ворид шудани маблағро дар ҳисоби бонкӣ санҷидед? Танҳо баъд тасдиқ кунед.")) return;
    if (action === "reject" && !window.confirm("Ин дархости пардохт рад карда шавад?")) return;
    setBusy(true); setMessage("");
    try { await adminApi(`/topups/${id}`, { method: "POST", body: JSON.stringify({ action }) }); setMessage(`Дархости #${id} коркард шуд.`); await load(); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Амалиёт иҷро нашуд"); }
    finally { setBusy(false); }
  }

  async function logout() {
    try { await adminApi("/logout", { method: "POST", body: "{}" }); } finally { sessionStorage.setItem("td-admin-logout-manual", "1"); setData(null); setPin(""); }
  }

  const tabs: Array<{ id: AdminTab; label: string; count?: number }> = [
    { id: "overview", label: "Шарҳи умумӣ" },
    { id: "receipts", label: "Чекҳо", count: data?.topups.length ?? 0 },
    { id: "orders", label: "Фармоишҳо", count: data?.orders.length ?? 0 },
    { id: "packages", label: "Бастаҳо", count: data?.products.length ?? 0 },
    { id: "stats", label: "Омор" },
  ];

  return (
    <SiteShell>
      <div className="mx-auto max-w-5xl px-4 py-5">
        <div className="flex items-center justify-between gap-3">
          <div><p className="text-xs font-semibold uppercase tracking-[.2em] text-gold">TAJ DONATOR</p><h1 className="mt-1 font-display text-3xl font-semibold">Admin Panel</h1></div>
          <Link to="/" className="glass-chip rounded-full px-4 py-2 text-sm">← Сайт</Link>
        </div>
        {!data ? <form onSubmit={login} className="glass-card mt-5 space-y-3 p-5">
          <h2 className="font-semibold">Воридшавии администратор</h2>
          <label className="block text-sm text-muted">Рақами телефон<input value={phone} onChange={(e) => setPhone(e.target.value)} type="tel" autoComplete="username" required className="glass-chip mt-2 min-h-12 w-full rounded-xl px-4 text-fg" placeholder="+992..." /></label>
          <label className="block text-sm text-muted">PIN<input value={pin} onChange={(e) => setPin(e.target.value)} type="password" inputMode="numeric" autoComplete="current-password" required className="glass-chip mt-2 min-h-12 w-full rounded-xl px-4 text-fg" placeholder="••••" /></label>
          <button disabled={busy} className="min-h-12 w-full rounded-full bg-gold font-bold text-ink disabled:opacity-50">{busy ? "Санҷиш…" : "Ворид шудан"}</button>
        </form> : <>
          <div className="mt-5 flex items-center justify-between"><h2 className="font-display text-xl font-semibold">Идоракунӣ</h2><button onClick={() => void logout()} className="glass-chip rounded-full px-4 py-2 text-sm">Баромадан</button></div>

          <nav aria-label="Қисмҳои асосии панели админ" className="mt-4 grid grid-cols-2 gap-3">
            {tabs.map((item) => <button key={item.id} type="button" onClick={() => { setTab(item.id); setMessage(""); }} aria-pressed={tab === item.id} className={`flex min-h-20 flex-col items-center justify-center gap-1 rounded-2xl border px-3 py-4 text-center text-base font-bold transition-colors ${tab === item.id ? "border-gold bg-gold text-ink shadow-lg" : "glass-chip border-white/10 text-fg"}`}>
              {item.label}{item.count !== undefined ? <span className={`rounded-full px-2 py-0.5 text-xs ${tab === item.id ? "bg-black/10" : "bg-white/10"}`}>{item.count}</span> : null}
            </button>)}
          </nav>

          <section className="mt-3 grid grid-cols-2 gap-3"><div className="glass-card p-4"><p className="text-xs text-muted">Муштариён</p><p className="mt-2 font-display text-3xl font-bold text-gold">{data.stats.users}</p></div><div className="glass-card p-4"><p className="text-xs text-muted">Бастаҳо</p><p className="mt-2 font-display text-3xl font-bold text-gold">{data.stats.products}</p></div><div className="glass-card p-4"><p className="text-xs text-muted">Фармоишҳо</p><p className="mt-2 font-display text-3xl font-bold text-gold">{data.stats.orders}</p></div><div className="glass-card p-4"><p className="text-xs text-muted">Чекҳои интизор</p><p className="mt-2 font-display text-3xl font-bold text-gold">{data.stats.pending_topups || 0}</p></div></section>
          <section className="mt-3 grid grid-cols-2 gap-3"><div className="glass-card p-4"><p className="text-xs text-muted">Муштариён</p><p className="mt-2 font-display text-3xl font-bold text-gold">{data.stats.users}</p></div><div className="glass-card p-4"><p className="text-xs text-muted">Бастаҳо</p><p className="mt-2 font-display text-3xl font-bold text-gold">{data.stats.products}</p></div><div className="glass-card p-4"><p className="text-xs text-muted">Фармоишҳо</p><p className="mt-2 font-display text-3xl font-bold text-gold">{data.stats.orders}</p></div><div className="glass-card p-4"><p className="text-xs text-muted">Чекҳои интизор</p><p className="mt-2 font-display text-3xl font-bold text-gold">{data.stats.pending_topups || 0}</p></div></section>
          {tab === "receipts" ? <section className="glass-card mt-3 p-4">
            <div><h3 className="font-semibold text-lg">Чекҳо ва дархостҳои баланс</h3><p className="mt-1 text-xs text-muted">Тасдиқ танҳо пас аз санҷидани воридшавии маблағ дар ҳисоби бонкӣ иҷозат аст.</p></div>
            <div className="mt-4 space-y-3">{data.topups.map((topup) => <article key={topup.id} className="rounded-xl border border-white/10 bg-white/[.035] p-3"><div className="flex flex-wrap items-center justify-between gap-2"><strong>#{topup.id} · {topup.amount_somoni} TJS</strong><span className="text-xs text-muted">{topup.bank.toUpperCase()} · User {topup.user_id}</span></div><p className="mt-1 text-xs text-muted">{topup.proof_submitted ? "Чек фиристода шудааст" : "Чек ҳоло пешниҳод нашудааст"}</p><div className="mt-3 flex gap-2"><button disabled={busy || !topup.proof_submitted} onClick={() => void topupAction(topup.id, "approve")} className="min-h-10 flex-1 rounded-full bg-emerald-400 px-3 text-sm font-bold text-black disabled:opacity-40">Тасдиқ ва пур кардан</button><button disabled={busy} onClick={() => void topupAction(topup.id, "reject")} className="glass-chip min-h-10 rounded-full px-4 text-sm disabled:opacity-40">Рад</button></div></article>)}{data.topups.length === 0 ? <EmptyState text="Дархости чек ё пуркунии баланс нест." /> : null}</div>
          </section> : null}

          {tab === "orders" ? <section className="glass-card mt-3 p-4"><h3 className="font-semibold text-lg">Фармоишҳо</h3><div className="mt-4 space-y-3">{data.orders.map((order) => <article key={order.id} className="rounded-xl border border-white/10 bg-white/[.035] p-3 text-sm"><div className="flex flex-wrap justify-between gap-3"><strong>#{order.id} · {order.amount_somoni} TJS</strong><span className="text-gold">{order.status}</span></div><p className="mt-1 text-xs text-muted">User {order.user_id} · Product {order.product_id} · ID {order.recipient}</p></article>)}{data.orders.length === 0 ? <EmptyState text="Ҳоло фармоише нест." /> : null}</div></section> : null}

          {tab === "packages" ? <section className="glass-card mt-3 p-4"><div><h3 className="font-semibold text-lg">Бастаҳо ва нархҳо</h3><p className="mt-1 text-xs text-muted">Нарх ва ҳолати дастрасии ҳар бастаро идора кунед.</p></div><div className="mt-4 space-y-3">{data.products.map((product) => <ProductEditor key={product.id} product={product} disabled={busy} onSave={saveProduct} />)}{data.products.length === 0 ? <EmptyState text="Бастае ёфт нашуд." /> : null}</div></section> : null}

          {tab === "stats" ? <section className="glass-card mt-3 p-4"><h3 className="font-semibold text-lg">Омори умумӣ</h3><div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {([[ "Муштариён", data.stats.users ], [ "Бастаҳо", data.stats.products ], [ "Фармоишҳо", data.stats.orders ], [ "Чекҳои интизор", data.stats.pending_topups || 0 ]] as const).map(([label, value]) => <div key={label} className="glass-card p-4"><p className="text-xs text-muted">{label}</p><p className="mt-2 font-display text-3xl font-bold text-gold">{value}</p></div>)}
          </div></section> : null}
        </>}
        {message ? <p role="status" className="glass-card mt-3 p-3 text-sm">{message}</p> : null}
        {data ? <p className="mt-4 text-xs text-muted">Тасдиқи чекҳо ва воридшавии маблағ бояд танҳо баъди санҷиши воқеии амалиёти бонкӣ анҷом дода шавад.</p> : null}
      </div>
    </SiteShell>
  );
}

function EmptyState({ text }: { text: string }) {
  return <div className="rounded-xl border border-dashed border-white/15 px-4 py-8 text-center text-sm text-muted">{text}</div>;
}

function ProductEditor({ product, disabled, onSave }: { product: Product; disabled: boolean; onSave: (product: Product) => void }) {
  const [price, setPrice] = useState(String(product.price_somoni));
  const [active, setActive] = useState(product.active);
  return <div className="rounded-xl border border-white/10 bg-white/[.035] p-3">
    <div className="flex items-start justify-between gap-3"><div className="min-w-0"><p className="font-semibold">{product.name}</p><p className="text-xs text-muted">{product.category} · {product.quantity} дона · ID {product.id}</p></div><label className="flex items-center gap-2 text-xs text-muted"><input type="checkbox" checked={active} onChange={(e) => setActive(e.target.checked)} />Фаъол</label></div>
    <div className="mt-3 flex gap-2"><input type="number" min="0" step="0.01" value={price} onChange={(e) => setPrice(e.target.value)} className="glass-chip min-h-11 min-w-0 flex-1 rounded-xl px-3" /><button disabled={disabled || !Number.isFinite(Number(price)) || Number(price) < 0} onClick={() => onSave({ ...product, price_somoni: Number(price), active })} className="rounded-full bg-gold px-4 text-sm font-bold text-ink disabled:opacity-50">Сабт</button></div>
  </div>;
}
