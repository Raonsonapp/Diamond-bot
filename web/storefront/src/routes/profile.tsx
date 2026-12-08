import { createFileRoute, Link } from "@tanstack/react-router";
import { ChevronRight, Gift, Globe, Headphones, Instagram, Lock, Moon, Receipt, Send, Settings, Shield } from "lucide-react";
import { useEffect, useState } from "react";
import { SiteShell } from "@/components/site-shell";
import { apiGetLedger, apiGetName, apiGetOrders, apiSaveName } from "@/lib/api";
import { t, useLang, type Lang } from "@/lib/i18n";
import { money } from "@/lib/orders";
import { loadReviews, type ReviewItem } from "@/lib/shop-ai";
import { useTheme, type Theme } from "@/lib/theme";

export const Route = createFileRoute("/profile")({ component: ProfilePage });

const LANGS: { id: Lang; label: string }[] = [
  { id: "tg", label: "Тоҷикӣ" },
  { id: "ru", label: "Русский" },
  { id: "en", label: "English" },
  { id: "uz", label: "Oʻzbek" },
];

function guestNo(): string {
  const key = "taj-donator-guest";
  const saved = localStorage.getItem(key);
  if (saved) return saved;
  const next = String(10000 + Math.floor(Math.random() * 90000));
  localStorage.setItem(key, next);
  return next;
}

function ProfilePage() {
  const { lang, setLang } = useLang();
  const { theme, setTheme } = useTheme();
  const [name, setName] = useState("");
  const [saved, setSaved] = useState(false);
  const [guest, setGuest] = useState("");
  const [orders, setOrders] = useState(0);
  const [spent, setSpent] = useState(0);
  const [openLang, setOpenLang] = useState(false);
  const [openTheme, setOpenTheme] = useState(false);
  const [openCoupon, setOpenCoupon] = useState(false);
  const [reviews, setReviews] = useState<ReviewItem[]>([]);

  useEffect(() => {
    void apiGetName().then(setName);
    setGuest(guestNo());
    void apiGetOrders().then((rows) => setOrders(rows.length));
    void apiGetLedger().then((rows) => {
      const sum = rows.filter((row) => row.amount < 0).reduce((acc, row) => acc + Math.abs(row.amount), 0);
      setSpent(sum);
    });
    void loadReviews().then(setReviews);
  }, []);

  async function save() {
    await apiSaveName(name);
    setSaved(true);
  }

  const initial = (name.trim() || "T").slice(0, 1).toUpperCase();
  const langLabel = LANGS.find((item) => item.id === lang)?.label ?? lang;

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-5">
        <h1 className="font-display text-3xl font-semibold">{t(lang, "profileTitle")}</h1>
        <div className="glass-card mt-4 p-4">
          <div className="flex items-center gap-3">
            <span className="grid size-12 shrink-0 place-items-center rounded-full bg-gold font-display text-lg font-semibold text-ink">
              {initial}
            </span>
            <div className="min-w-0 flex-1">
              <p className="truncate font-semibold">{name.trim() || "TAJ DONATOR"}</p>
              <p className="text-xs text-muted">№{guest || "—"}</p>
            </div>
          </div>
          <label className="mt-4 block text-xs text-muted" htmlFor="display-name">
            {t(lang, "displayName")}
          </label>
          <div className="mt-1 flex gap-2">
            <input
              id="display-name"
              value={name}
              onChange={(event) => {
                setName(event.target.value);
                setSaved(false);
              }}
              className="min-h-11 flex-1 rounded-2xl border border-line bg-bg px-3 text-sm"
            />
            <button type="button" onClick={() => void save()} className="min-h-11 rounded-full bg-gold px-4 text-sm font-semibold text-ink">
              {saved ? t(lang, "copied") : t(lang, "saveName")}
            </button>
          </div>
        </div>

        <div className="mt-3 grid grid-cols-3 gap-2">
          {[
            { n: String(orders), label: t(lang, "statOrders") },
            { n: money(spent), label: t(lang, "statSpent") },
            { n: "0", label: t(lang, "statRefs") },
          ].map((item) => (
            <div key={item.label} className="glass-card px-3 py-3 text-center">
              <p className="font-display text-xl font-semibold tabular-nums">{item.n}</p>
              <p className="mt-1 text-[11px] text-muted">{item.label}</p>
            </div>
          ))}
        </div>

        <p className="glass-card mt-3 p-4 text-sm text-muted">{t(lang, "quickLoginNote")}</p>

        <div className="glass-card mt-3 divide-y divide-line overflow-hidden">
          <Link to="/settings" className="flex min-h-14 items-center gap-3 px-4">
            <Settings className="size-5 text-gold" />
            <span className="flex-1 font-semibold">{t(lang, "settingsRow")}</span>
            <ChevronRight className="size-4 text-muted" />
          </Link>
          <Link to="/orders" className="flex min-h-14 items-center gap-3 px-4">
            <Receipt className="size-5 text-gold" />
            <span className="flex-1 font-semibold">{t(lang, "openOrders")}</span>
            <ChevronRight className="size-4 text-muted" />
          </Link>
          <button type="button" onClick={() => setOpenCoupon((value) => !value)} className="flex min-h-14 w-full items-center gap-3 px-4 text-left">
            <Gift className="size-5 text-gold" />
            <span className="flex-1 font-semibold">{t(lang, "coupons")}</span>
            <ChevronRight className="size-4 text-muted" />
          </button>
          {openCoupon ? <p className="px-4 py-3 text-sm text-muted">{t(lang, "couponsEmpty")}</p> : null}
          <Link to="/support" className="flex min-h-14 items-center gap-3 px-4">
            <Headphones className="size-5 text-gold" />
            <span className="flex-1 font-semibold">{t(lang, "openSupport")}</span>
            <ChevronRight className="size-4 text-muted" />
          </Link>
          <Link to="/how" className="flex min-h-14 items-center gap-3 px-4">
            <Shield className="size-5 text-gold" />
            <span className="flex-1 font-semibold">{t(lang, "openHow")}</span>
            <ChevronRight className="size-4 text-muted" />
          </Link>
        </div>

        <div className="glass-card mt-3 overflow-hidden">
          <button type="button" onClick={() => setOpenLang((value) => !value)} className="flex min-h-14 w-full items-center gap-3 px-4 text-left">
            <Globe className="size-5 text-gold" />
            <span className="flex-1 font-semibold">{t(lang, "langRow")}</span>
            <span className="text-sm text-muted">{langLabel}</span>
          </button>
          {openLang ? (
            <div className="grid grid-cols-2 gap-2 px-4 pb-4">
              {LANGS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setLang(item.id)}
                  className={`min-h-11 rounded-full text-sm font-semibold ${lang === item.id ? "bg-gold text-ink" : "bg-raised"}`}
                >
                  {item.label}
                </button>
              ))}
            </div>
          ) : null}
          <button type="button" onClick={() => setOpenTheme((value) => !value)} className="flex min-h-14 w-full items-center gap-3 border-t border-line px-4 text-left">
            <Moon className="size-5 text-gold" />
            <span className="flex-1 font-semibold">{t(lang, "themeRow")}</span>
            <span className="text-sm text-muted">{theme === "dark" ? t(lang, "themeDark") : t(lang, "themeLight")}</span>
          </button>
          {openTheme ? (
            <div className="grid grid-cols-2 gap-2 px-4 pb-4">
              {(["dark", "light"] as Theme[]).map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => setTheme(item)}
                  className={`min-h-11 rounded-full text-sm font-semibold ${theme === item ? "bg-gold text-ink" : "bg-raised"}`}
                >
                  {item === "dark" ? t(lang, "themeDark") : t(lang, "themeLight")}
                </button>
              ))}
            </div>
          ) : null}
        </div>

        <div className="glass-card mt-3 divide-y divide-line overflow-hidden">
          <a href="https://www.instagram.com/taj.donator" target="_blank" rel="noreferrer" className="flex min-h-14 items-center gap-3 px-4">
            <Instagram className="size-5 text-gold" />
            <span className="flex-1 font-semibold">{t(lang, "ig")}</span>
            <ChevronRight className="size-4 text-muted" />
          </a>
          <a href="https://t.me/TAJ_DONATOR" target="_blank" rel="noreferrer" className="flex min-h-14 items-center gap-3 px-4">
            <Send className="size-5 text-gold" />
            <span className="flex-1 font-semibold">{t(lang, "tgChannel")}</span>
            <ChevronRight className="size-4 text-muted" />
          </a>
          <a href="https://t.me/FF_MARGEDAR_BOT" target="_blank" rel="noreferrer" className="flex min-h-14 items-center gap-3 px-4">
            <Send className="size-5 text-gold" />
            <span className="flex-1 font-semibold">{t(lang, "tgBot")}</span>
            <ChevronRight className="size-4 text-muted" />
          </a>
        </div>

        <div className="mt-5 flex items-end justify-between">
          <h2 className="font-display text-xl font-semibold">{t(lang, "reviewsTitle")}</h2>
          <a href="https://t.me/OTZIV_TAJ_DONATOR" target="_blank" rel="noreferrer" className="text-sm font-semibold text-gold">
            {t(lang, "reviewsLead")}
          </a>
        </div>
        <div className="mt-3 flex gap-2 overflow-x-auto pb-1">
          {reviews.map((item, index) => (
            <article key={`${item.name}-${index}`} className="glass-card w-56 shrink-0 p-4">
              <p className="text-sm">{item.text}</p>
              <p className="mt-3 text-xs text-muted">{item.name}</p>
            </article>
          ))}
        </div>

        <div className="glass-card mt-3 p-4">
          <p className="flex items-center gap-2 font-semibold">
            <Lock className="size-4 text-gold" />
            {t(lang, "privacy")}
          </p>
          <p className="mt-2 text-sm text-muted">{t(lang, "disclaimer")}</p>
        </div>
      </div>
    </SiteShell>
  );
}