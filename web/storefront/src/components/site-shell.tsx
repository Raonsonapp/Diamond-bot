import { Link, useRouterState } from "@tanstack/react-router";
import { Bell, ClipboardCheck, House, MessageCircle, Moon, Plus, ShoppingCart, Sun, UserRound, Wallet, X } from "lucide-react";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { apiGetOrders } from "@/lib/api";
import { readCart, removeCart, type CartItem } from "@/lib/cart";
import { guestNo } from "@/lib/guest";
import { t, useLang } from "@/lib/i18n";
import { money, type Order } from "@/lib/orders";
import { askShop } from "@/lib/shop-ai";
import { useTheme } from "@/lib/theme";

const TABS = [
  { to: "/", key: "tabShop", icon: House, match: (path: string) => path === "/" || path.startsWith("/games") },
  { to: "/balance", key: "tabBalance", icon: Wallet, match: (path: string) => path.startsWith("/balance") },
  { to: "/orders", key: "tabOrders", icon: ClipboardCheck, match: (path: string) => path.startsWith("/orders") || path.startsWith("/story") },
  { to: "/profile", key: "tabProfile", icon: UserRound, match: (path: string) => path.startsWith("/profile") || path.startsWith("/settings") },
] as const;

type ChatRow = { role: "user" | "assistant"; content: string };

export function SiteShell({ children }: { children: ReactNode }) {
  const { lang } = useLang();
  const { theme, toggle } = useTheme();
  const path = useRouterState({ select: (state) => state.location.pathname });
  const detail = /^\/games\/.+/.test(path);
  const [balance, setBalance] = useState<number | null>(null);
  const [orders, setOrders] = useState<Order[]>([]);
  const [cart, setCart] = useState<CartItem[]>([]);
  const [guest, setGuest] = useState("");
  const [alertsOpen, setAlertsOpen] = useState(false);
  const [cartOpen, setCartOpen] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const [chatText, setChatText] = useState("");
  const [chatBusy, setChatBusy] = useState(false);
  const [chatRows, setChatRows] = useState<ChatRow[]>([]);

  useEffect(() => {
    void fetch("https://mahmadmurodov-ff-margedar-bot.hf.space/api/v1/me", { credentials: "include" })
      .then(async (res) => {
        if (!res.ok) {
          setBalance(null);
          return;
        }
        const data = (await res.json()) as { wallet_balance_somoni?: number };
        setBalance(Number(data.wallet_balance_somoni ?? 0));
      })
      .catch(() => setBalance(null));
    void apiGetOrders().then(setOrders);
    setCart(readCart());
    setGuest(guestNo());
  }, [path]);

  useEffect(() => {
    const sync = () => setCart(readCart());
    window.addEventListener("taj-cart", sync);
    return () => window.removeEventListener("taj-cart", sync);
  }, []);

  async function sendChat(event: FormEvent) {
    event.preventDefault();
    const content = chatText.trim();
    if (content.length < 2 || chatBusy) return;
    const next = [...chatRows, { role: "user" as const, content }];
    setChatRows(next);
    setChatText("");
    setChatBusy(true);
    const reply = await askShop({ data: { messages: next } });
    setChatRows((rows) => [...rows, { role: "assistant", content: reply.ok ? reply.text : t(lang, "aiDown") }]);
    setChatBusy(false);
  }

  return (
    <div className="min-h-screen bg-bg pb-24 text-fg">
      {detail ? null : (
        <header className="sticky top-0 z-40 bg-bg/85 backdrop-blur-xl">
          <div className="mx-auto flex h-16 max-w-6xl items-center gap-2 px-3">
            <Link to="/" className="flex shrink-0 items-center gap-2">
              <img src="/logo.png" alt="" className="size-10 rounded-xl object-cover shadow-card" />
              <span>
                <span className="block text-sm font-extrabold leading-none tracking-tight whitespace-nowrap">TAJ DONATOR</span>
                <span className="mt-1 flex items-center gap-1 text-xs text-muted">
                  <span className="size-1.5 rounded-full bg-gold" />
                  №{guest || "—"}
                </span>
              </span>
            </Link>
            <div className="ml-auto flex shrink-0 items-center gap-1">
              {balance === null ? (
                <a
                  href="https://mahmadmurodov-ff-margedar-bot.hf.space/"
                  target="_blank"
                  rel="noreferrer"
                  className="glass-chip flex h-9 items-center px-3 text-xs font-semibold"
                >
                  {t(lang, "openBot")}
                </a>
              ) : (
                <Link to="/balance" className="glass-chip flex h-9 items-center gap-1 pr-1 pl-2.5 text-xs font-semibold tabular-nums">
                  {money(balance)} TJS
                  <span className="grid size-7 place-items-center rounded-full bg-gold text-ink">
                    <Plus className="size-4" />
                  </span>
                </Link>
              )}
              <button
                type="button"
                onClick={toggle}
                className="glass-chip grid size-9 place-items-center"
                aria-label={theme === "dark" ? t(lang, "themeLight") : t(lang, "themeDark")}
              >
                {theme === "dark" ? <Sun className="size-5" /> : <Moon className="size-5" />}
              </button>
              <button
                type="button"
                onClick={() => setAlertsOpen(true)}
                className="glass-chip relative grid size-9 place-items-center"
                aria-label={t(lang, "notify")}
              >
                <Bell className="size-5" />
                {orders.length > 0 ? (
                  <span className="absolute -top-1 -right-1 grid min-w-4 place-items-center rounded-full bg-danger px-1 text-xs font-bold text-ink">
                    {orders.length > 9 ? "9" : orders.length}
                  </span>
                ) : null}
              </button>
            </div>
          </div>
        </header>
      )}
      <main>{children}</main>
      <footer className="mx-auto max-w-6xl px-4 py-6">
        <p className="text-xs text-muted">{t(lang, "disclaimer")}</p>
      </footer>
      <button
        type="button"
        onClick={() => setChatOpen(true)}
        aria-label={t(lang, "chat")}
        className="press fixed right-4 bottom-[5.6rem] z-30 grid size-[3.25rem] place-items-center rounded-full bg-gold text-ink shadow-card"
      >
        <MessageCircle className="size-6" />
        <span className="absolute top-1 right-1 size-2.5 rounded-full bg-raised" />
      </button>
      <nav className="fixed inset-x-0 bottom-2 z-40 px-3">
        <div className="mx-auto flex max-w-lg items-center gap-2">
          <div className="glass-chip flex h-16 flex-1 items-center justify-around px-1">
            {TABS.map((tab) => {
              const active = tab.match(path);
              const Icon = tab.icon;
              return (
                <Link
                  key={tab.to}
                  to={tab.to}
                  className={`press flex min-w-0 flex-1 flex-col items-center justify-center gap-0.5 text-nav leading-none font-semibold ${active ? "text-gold" : "text-muted"}`}
                >
                  <span className={`grid size-9 place-items-center rounded-full ${active ? "bg-raised" : ""}`}>
                    <Icon className="size-5" strokeWidth={active ? 2.4 : 1.75} />
                  </span>
                  <span className="max-w-full truncate">{t(lang, tab.key)}</span>
                </Link>
              );
            })}
          </div>
          <button
            type="button"
            onClick={() => setCartOpen(true)}
            className="glass-chip relative grid size-16 shrink-0 place-items-center rounded-full text-fg"
            aria-label={t(lang, "tabCart")}
          >
            <ShoppingCart className="size-6" />
            {cart.length > 0 ? (
              <span className="absolute top-2 right-2 grid min-w-4 place-items-center rounded-full bg-gold px-1 text-xs font-bold text-ink">
                {cart.length}
              </span>
            ) : null}
          </button>
        </div>
      </nav>
      {alertsOpen ? (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-bg/70 p-4">
          <div className="glass-card w-full max-w-md p-5">
            <div className="flex items-center justify-between gap-3">
              <h2 className="font-display text-xl font-semibold">{t(lang, "notify")}</h2>
              <button type="button" onClick={() => setAlertsOpen(false)} className="glass-chip grid size-10 place-items-center" aria-label={t(lang, "close")}>
                <X className="size-4" />
              </button>
            </div>
            <ul className="mt-4 space-y-2">
              {balance !== null && balance <= 0 ? (
                <li>
                  <Link to="/balance" onClick={() => setAlertsOpen(false)} className="block rounded-2xl bg-bg/50 px-4 py-3 text-sm">
                    {t(lang, "notifyTopup")}
                  </Link>
                </li>
              ) : null}
              {orders.slice(0, 6).map((order) => (
                <li key={order.id} className="rounded-2xl bg-bg/50 px-4 py-3 text-sm">
                  <p className="font-semibold">{t(lang, "notifySaved")}</p>
                  <p className="mt-1 text-muted">
                    {order.gameName} · {order.packLabel}
                  </p>
                </li>
              ))}
              {orders.length === 0 && (balance ?? 0) > 0 ? <li className="text-sm text-muted">{t(lang, "notifyEmpty")}</li> : null}
            </ul>
          </div>
        </div>
      ) : null}
      {cartOpen ? (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-bg/70 p-4">
          <div className="glass-card w-full max-w-md p-5">
            <div className="flex items-center justify-between gap-3">
              <h2 className="font-display text-xl font-semibold">{t(lang, "cartTitle")}</h2>
              <button type="button" onClick={() => setCartOpen(false)} className="glass-chip grid size-10 place-items-center" aria-label={t(lang, "close")}>
                <X className="size-4" />
              </button>
            </div>
            {cart.length === 0 ? <p className="mt-4 text-sm text-muted">{t(lang, "cartEmpty")}</p> : null}
            <ul className="mt-4 space-y-2">
              {cart.map((item) => (
                <li key={item.id} className="flex items-center justify-between gap-3 rounded-2xl bg-bg/50 px-4 py-3 text-sm">
                  <span>
                    <span className="block font-semibold">{item.gameName}</span>
                    <span className="text-muted">{item.label}</span>
                  </span>
                  <span className="flex items-center gap-3">
                    <span className="font-semibold tabular-nums text-gold">{money(item.price)}</span>
                    <button type="button" onClick={() => setCart(removeCart(item.id))} className="text-muted" aria-label={t(lang, "close")}>
                      <X className="size-4" />
                    </button>
                  </span>
                </li>
              ))}
            </ul>
            {cart[0] ? (
              <Link
                to="/games/$slug"
                params={{ slug: cart[0].gameSlug }}
                onClick={() => setCartOpen(false)}
                className="mt-4 flex min-h-12 items-center justify-center rounded-full bg-gold font-semibold text-ink"
              >
                {t(lang, "stepBuy")}
              </Link>
            ) : null}
          </div>
        </div>
      ) : null}
      {chatOpen ? (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-bg/70 p-3">
          <div className="glass-card flex h-[70vh] w-full max-w-md flex-col p-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <h2 className="font-display text-xl font-semibold">{t(lang, "chat")}</h2>
                <p className="text-xs text-muted">{t(lang, "askHint")}</p>
              </div>
              <button type="button" onClick={() => setChatOpen(false)} className="glass-chip grid size-10 place-items-center" aria-label={t(lang, "close")}>
                <X className="size-4" />
              </button>
            </div>
            <div className="mt-3 flex-1 space-y-2 overflow-y-auto">
              {chatRows.length === 0 ? <p className="text-sm text-muted">{t(lang, "askHint")}</p> : null}
              {chatRows.map((row, index) => (
                <p
                  key={`${row.role}-${index}`}
                  className={`max-w-[90%] rounded-2xl px-3 py-2 text-sm ${row.role === "user" ? "ml-auto bg-gold text-ink" : "bg-raised"}`}
                >
                  {row.content}
                </p>
              ))}
              {chatBusy ? <p className="text-sm text-muted">{t(lang, "aiWait")}</p> : null}
            </div>
            <form onSubmit={(event) => void sendChat(event)} className="mt-3 flex gap-2">
              <input
                value={chatText}
                onChange={(event) => setChatText(event.target.value)}
                placeholder={t(lang, "askPh")}
                className="min-h-11 flex-1 rounded-full border border-line bg-bg px-4 text-sm"
              />
              <button type="submit" disabled={chatBusy} className="min-h-11 rounded-full bg-gold px-4 text-sm font-semibold text-ink disabled:opacity-50">
                {t(lang, "send")}
              </button>
            </form>
          </div>
        </div>
      ) : null}
    </div>
  );
}
