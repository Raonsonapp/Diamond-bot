import { createFileRoute, Link } from "@tanstack/react-router";
import { ChevronRight, Gift, Globe, Headphones, Instagram, Lock, LogOut, Moon, Receipt, Send, Settings, Shield } from "lucide-react";
import { useEffect, useState } from "react";
import { SiteShell } from "@/components/site-shell";
import { API_BASE, apiGetLedger, apiGetName, apiGetOrders, apiSaveName } from "@/lib/api";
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
  const [phone, setPhone] = useState("");
  const [registered, setRegistered] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [telegramUsername, setTelegramUsername] = useState("");
  const [avatarUrl, setAvatarUrl] = useState("");
  const [challenge, setChallenge] = useState("");
  const [verificationUrl, setVerificationUrl] = useState("");
  const [otp, setOtp] = useState("");
  const [registrationBusy, setRegistrationBusy] = useState(false);
  const [registrationMessage, setRegistrationMessage] = useState("");
  const [logoutBusy, setLogoutBusy] = useState(false);

  useEffect(() => {
    void apiGetName().then(setName);
    setGuest(guestNo());
    void apiGetOrders().then((rows) => setOrders(rows.length));
    void apiGetLedger().then((rows) => {
      const sum = rows.filter((row) => row.amount < 0).reduce((acc, row) => acc + Math.abs(row.amount), 0);
      setSpent(sum);
    });
    void loadReviews().then(setReviews);
    const savedChallenge = sessionStorage.getItem("td-registration-challenge") ?? "";
    const savedUrl = sessionStorage.getItem("td-registration-url") ?? "";
    if (savedChallenge && savedUrl) {
      setChallenge(savedChallenge);
      setVerificationUrl(savedUrl);
    }
    void fetch(`${API_BASE}/api/v1/me`, { credentials: "include", cache: "no-store" }).then(async (response) => {
      if (!response.ok) return;
      const profile = await response.json();
      setRegistered(true);
      setIsAdmin(Boolean(profile.is_admin));
      setPhone(profile.phone ?? "");
      setTelegramUsername(profile.username ?? "");
      setAvatarUrl(profile.avatar_url ? `${profile.avatar_url}?v=${Date.now()}` : "");
      if (profile.name) setName(profile.name);
    }).catch(() => undefined);
  }, []);

  async function save() {
    await apiSaveName(name);
    setSaved(true);
  }

  async function startRegistration() {
    setRegistrationBusy(true);
    setRegistrationMessage("Дархост фиристода мешавад…");
    try {
      const response = await fetch(`${API_BASE}/api/v1/auth/registration/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({}),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.message || data.error || "Хатои бақайдгирӣ");
      setChallenge(data.challenge);
      setVerificationUrl(data.verification_url);
      sessionStorage.setItem("td-registration-challenge", data.challenge);
      sessionStorage.setItem("td-registration-url", data.verification_url);
      setRegistrationMessage("Ба боти Telegram гузар, START-ро пахш кун ва тугмаи «Рақами телефони ман»-ро интихоб намо. Баъди тасдиқи рақам рамзи 6-рақама меояд.");
    } catch (error) {
      setRegistrationMessage(error instanceof Error ? error.message : "Хатои пайвастшавӣ");
    } finally {
      setRegistrationBusy(false);
    }
  }

  async function verifyRegistration() {
    if (!challenge || !/^\d{6}$/.test(otp)) {
      setRegistrationMessage("Рамзи 6-рақамаро дуруст ворид кун.");
      return;
    }
    setRegistrationBusy(true);
    setRegistrationMessage("Рамз санҷида мешавад…");
    try {
      const response = await fetch(`${API_BASE}/api/v1/auth/registration/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ challenge, code: otp }),
      });
      const data = await response.json();
      if (!response.ok) {
        const messages: Record<string, string> = {
          invalid_code: "Рамз нодуруст аст.",
          challenge_expired: "Муҳлати рамз гузашт. Аз нав оғоз кун.",
          code_not_ready_or_locked: "Рамз ҳоло омода нест ё дархост маҳдуд шудааст.",
        };
        throw new Error(messages[data.error] || data.message || "Тасдиқ иҷро нашуд.");
      }
      setRegistered(true);
      setIsAdmin(Boolean(data.user.is_admin));
      setPhone(data.user.phone || phone);
      setTelegramUsername(data.user.username || "");
      if (data.user.name) setName(data.user.name);
      setAvatarUrl(`${API_BASE}/api/v1/me/avatar?v=${Date.now()}`);
      setRegistrationMessage("Бақайдгирӣ бомуваффақият анҷом ёфт!");
      setChallenge("");
      setVerificationUrl("");
      setOtp("");
      sessionStorage.removeItem("td-registration-challenge");
      sessionStorage.removeItem("td-registration-url");
    } catch (error) {
      setRegistrationMessage(error instanceof Error ? error.message : "Хатои пайвастшавӣ");
    } finally {
      setRegistrationBusy(false);
    }
  }

  async function logoutCustomer() {
    if (logoutBusy) return;
    setLogoutBusy(true);
    setRegistrationMessage("");
    try {
      const response = await fetch(`${API_BASE}/api/v1/auth/logout`, {
        method: "POST",
        credentials: "include",
        cache: "no-store",
      });
      if (!response.ok) throw new Error("Баромадан иҷро нашуд. Аз нав кӯшиш кун.");
      setRegistered(false);
      setIsAdmin(false);
      setPhone("");
      setTelegramUsername("");
      setAvatarUrl("");
      setName("");
      setOrders(0);
      setSpent(0);
      setChallenge("");
      setVerificationUrl("");
      setOtp("");
      sessionStorage.removeItem("td-registration-challenge");
      sessionStorage.removeItem("td-registration-url");
      setRegistrationMessage("Аз ҳисоб баромадӣ. Ҳисоби пешина нигоҳ дошта шуд; акнун метавонӣ бо рақами дигар ворид шавӣ.");
    } catch (error) {
      setRegistrationMessage(error instanceof Error ? error.message : "Хатои пайвастшавӣ");
    } finally {
      setLogoutBusy(false);
    }
  }

  function cancelRegistration() {
    setChallenge("");
    setVerificationUrl("");
    setOtp("");
    sessionStorage.removeItem("td-registration-challenge");
    sessionStorage.removeItem("td-registration-url");
    setRegistrationMessage("Дархости бақайдгирӣ дар ин браузер бекор карда шуд. Ҳисоб ё маълумот нест карда нашуд.");
  }

  const initial = (name.trim() || "T").slice(0, 1).toUpperCase();
  const langLabel = LANGS.find((item) => item.id === lang)?.label ?? lang;

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-5">
        <h1 className="font-display text-3xl font-semibold">{t(lang, "profileTitle")}</h1>
        <div className="glass-card mt-4 p-4">
          <div className="flex items-center gap-3">
            {avatarUrl ? (
              <img src={avatarUrl} alt="Telegram profile" className="size-12 shrink-0 rounded-full object-cover" />
            ) : (
              <span className="grid size-12 shrink-0 place-items-center rounded-full bg-gold font-display text-lg font-semibold text-ink">
                {initial}
              </span>
            )}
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

        <section className="glass-card mt-3 p-4">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="font-semibold">Регистрация тавассути Telegram</h2>
              <p className="mt-1 text-xs text-muted">Рақам танҳо тавассути тугмаи мубодилаи contact дар Telegram тасдиқ мешавад. Рақами дигарон ба корбарон нишон дода намешавад.</p>
            </div>
            {registered ? <span className="rounded-full bg-emerald-500/15 px-3 py-1 text-xs font-semibold text-emerald-400">Тасдиқ шуд</span> : null}
          </div>
          {registered ? (
            <div className="mt-3 space-y-3 text-sm">
              <p>📱 Телефон: <strong>{phone}</strong></p>
              {telegramUsername ? <p className="text-muted">Telegram: @{telegramUsername}</p> : null}
              <button type="button" disabled={logoutBusy} onClick={() => void logoutCustomer()} className="flex min-h-11 w-full items-center justify-center gap-2 rounded-full border border-red-400/30 bg-red-500/10 px-4 font-semibold text-red-300 disabled:opacity-50">
                <LogOut className="size-4" />{logoutBusy ? "Баромада истодааст…" : "Баромадан аз ҳисоб"}
              </button>
            </div>
          ) : (
            <>
              {!challenge ? (
                <button type="button" disabled={registrationBusy} onClick={() => void startRegistration()} className="mt-3 min-h-11 w-full rounded-full bg-gold px-4 text-sm font-semibold text-ink disabled:opacity-50">
                  {registrationBusy ? "Лаҳза…" : "Гирифтани рамзи 6-рақама"}
                </button>
              ) : (
                <div className="mt-3 space-y-3">
                  <a href={verificationUrl} target="_blank" rel="noreferrer" className="flex min-h-11 items-center justify-center rounded-full bg-emerald-600 px-4 text-sm font-semibold text-white">
                    Кушодани боти Telegram
                  </a>
                  <label htmlFor="registration-code" className="block text-xs text-muted">Рамзи 6-рақама</label>
                  <input
                    id="registration-code"
                    type="text"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    maxLength={6}
                    value={otp}
                    onChange={(event) => setOtp(event.target.value.replace(/\D/g, "").slice(0, 6))}
                    placeholder="000000"
                    className="min-h-11 w-full rounded-2xl border border-line bg-bg px-3 text-center text-lg tracking-[0.35em]"
                  />
                  <button type="button" disabled={registrationBusy} onClick={() => void verifyRegistration()} className="min-h-11 w-full rounded-full bg-gold px-4 text-sm font-semibold text-ink disabled:opacity-50">
                    {registrationBusy ? "Санҷиш…" : "Тасдиқи регистрация"}
                  </button>
                  <button type="button" disabled={registrationBusy} onClick={cancelRegistration} className="min-h-10 w-full rounded-full border border-line px-4 text-sm text-muted disabled:opacity-50">
                    Бекор кардани бақайдгирӣ
                  </button>
                </div>
              )}
              {registrationMessage ? <p role="status" className="mt-3 text-xs text-muted">{registrationMessage}</p> : null}
            </>
          )}
        </section>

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

        {isAdmin ? <Link to="/admin" className="glass-card mt-3 flex min-h-14 items-center gap-3 px-4"><Shield className="size-5 text-gold" /><span className="flex-1 font-semibold">Панели администратор</span><ChevronRight className="size-4 text-muted" /></Link> : null}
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