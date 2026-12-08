import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { ChevronLeft, ChevronRight, Fingerprint, Globe, Lock, Moon, Phone, Shield, Trash2, UserRound, X } from "lucide-react";
import { useEffect, useState } from "react";
import { SiteShell } from "@/components/site-shell";
import { apiClearDevice, apiGetName, apiGetPhone, apiSavePhone } from "@/lib/api";
import { guestNo } from "@/lib/guest";
import { t, useLang, type Lang } from "@/lib/i18n";
import { useTheme, type Theme } from "@/lib/theme";

export const Route = createFileRoute("/settings")({ component: SettingsPage });

const LANGS: { id: Lang; label: string }[] = [
  { id: "tg", label: "Тоҷикӣ" },
  { id: "ru", label: "Русский" },
  { id: "en", label: "English" },
  { id: "uz", label: "Oʻzbek" },
];

function SettingsPage() {
  const { lang, setLang } = useLang();
  const { theme, setTheme } = useTheme();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [guest, setGuest] = useState("");
  const [phone, setPhone] = useState("");
  const [draft, setDraft] = useState("");
  const [editing, setEditing] = useState(false);
  const [saved, setSaved] = useState(false);
  const [finger, setFinger] = useState(false);
  const [openLang, setOpenLang] = useState(false);
  const [openTheme, setOpenTheme] = useState(false);
  const [privacy, setPrivacy] = useState(false);

  useEffect(() => {
    void apiGetName().then(setName);
    void apiGetPhone().then((value) => {
      setPhone(value);
      setDraft(value);
    });
    setGuest(guestNo());
    setFinger(localStorage.getItem("taj-finger") === "1");
  }, []);

  async function savePhone() {
    await apiSavePhone(draft);
    const next = await apiGetPhone();
    setPhone(next);
    setDraft(next);
    setEditing(false);
    setSaved(true);
  }

  function toggleFinger() {
    const next = !finger;
    setFinger(next);
    localStorage.setItem("taj-finger", next ? "1" : "0");
  }

  function logout() {
    localStorage.removeItem("taj-donator-name");
    localStorage.removeItem("taj-donator-phone");
    void navigate({ to: "/" });
  }

  function wipe() {
    if (!window.confirm(t(lang, "deleteAsk"))) return;
    apiClearDevice();
    window.location.assign("/");
  }

  const langLabel = LANGS.find((item) => item.id === lang)?.label ?? lang;

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-4">
        <div className="flex items-center gap-3">
          <Link to="/profile" className="glass-chip grid size-11 place-items-center" aria-label={t(lang, "profileTitle")}>
            <ChevronLeft className="size-5" />
          </Link>
          <div>
            <p className="text-xs text-muted">{t(lang, "profileTitle")}</p>
            <p className="font-semibold">{t(lang, "settingsTitle")}</p>
          </div>
        </div>
        <h1 className="mt-5 font-display text-4xl font-semibold">{t(lang, "settingsTitle")}</h1>

        <p className="mt-6 text-xs font-semibold tracking-wide text-muted uppercase">{t(lang, "accountSection")}</p>
        <div className="glass-card mt-2 divide-y divide-line overflow-hidden">
          <div className="flex items-center gap-3 px-4 py-3">
            <span className="grid size-10 place-items-center rounded-xl bg-gold text-ink">
              <UserRound className="size-5" />
            </span>
            <div className="min-w-0">
              <p className="truncate font-semibold">{name.trim() || "TAJ DONATOR"}</p>
              <p className="text-sm text-muted">
                {t(lang, "customerNo")} №{guest || "—"}
              </p>
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="flex items-center gap-3">
              <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-gold/20 text-gold">
                <Phone className="size-5" />
              </span>
              <div className="min-w-0 flex-1">
                <p className="font-semibold">{t(lang, "phone")}</p>
                <p className="text-sm text-muted">
                  {phone ? (saved ? `${phone} · ${t(lang, "phoneSaved")}` : phone) : t(lang, "phoneEmpty")}
                </p>
              </div>
              <button type="button" onClick={() => setEditing((value) => !value)} className="flex items-center gap-1 text-sm text-muted">
                {phone ? t(lang, "change") : t(lang, "addPhone")}
                <ChevronRight className="size-4" />
              </button>
            </div>
            {editing ? (
              <div className="mt-3 flex gap-2">
                <input
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  inputMode="tel"
                  placeholder="+992"
                  className="min-h-11 flex-1 rounded-full border border-line bg-bg px-4 text-sm"
                />
                <button type="button" onClick={() => void savePhone()} className="min-h-11 rounded-full bg-gold px-4 text-sm font-semibold text-ink">
                  {t(lang, "saveName")}
                </button>
              </div>
            ) : null}
          </div>
        </div>

        <p className="mt-6 text-xs font-semibold tracking-wide text-muted uppercase">{t(lang, "securitySection")}</p>
        <div className="glass-card mt-2 divide-y divide-line overflow-hidden">
          <button type="button" onClick={toggleFinger} className="flex w-full items-center gap-3 px-4 py-3 text-left">
            <span className="grid size-10 place-items-center rounded-xl bg-gold/20 text-gold">
              <Fingerprint className="size-5" />
            </span>
            <span className="min-w-0 flex-1">
              <span className="block font-semibold">{t(lang, "finger")}</span>
              <span className="block text-sm text-muted">{t(lang, "fingerSub")}</span>
            </span>
            <span className="flex items-center gap-1 text-sm text-muted">
              {finger ? t(lang, "on") : t(lang, "off")}
              <ChevronRight className="size-4" />
            </span>
          </button>
          {finger ? <p className="px-4 py-3 text-sm text-muted">{t(lang, "fingerNote")}</p> : null}
          <div className="flex items-center gap-3 px-4 py-3">
            <span className="grid size-10 place-items-center rounded-xl bg-raised text-gold">
              <Lock className="size-5" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="font-semibold">{t(lang, "devices")}</p>
              <p className="text-sm text-muted">{t(lang, "devicesSub")}</p>
            </div>
            <span className="text-sm text-muted">1</span>
          </div>
        </div>

        <p className="mt-6 text-xs font-semibold tracking-wide text-muted uppercase">{t(lang, "generalSection")}</p>
        <div className="glass-card mt-2 overflow-hidden">
          <button type="button" onClick={() => setOpenLang((value) => !value)} className="flex w-full items-center gap-3 px-4 py-3 text-left">
            <span className="grid size-10 place-items-center rounded-xl bg-gold/20 text-gold">
              <Globe className="size-5" />
            </span>
            <span className="flex-1 font-semibold">{t(lang, "langRow")}</span>
            <span className="flex items-center gap-1 text-sm text-muted">
              {langLabel}
              <ChevronRight className="size-4" />
            </span>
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
          <button type="button" onClick={() => setOpenTheme((value) => !value)} className="flex w-full items-center gap-3 border-t border-line px-4 py-3 text-left">
            <span className="grid size-10 place-items-center rounded-xl bg-raised text-muted">
              <Moon className="size-5" />
            </span>
            <span className="flex-1 font-semibold">{t(lang, "themeRow")}</span>
            <span className="flex items-center gap-1 text-sm text-muted">
              {theme === "dark" ? t(lang, "themeDark") : t(lang, "themeLight")}
              <ChevronRight className="size-4" />
            </span>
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
          <button type="button" onClick={() => setPrivacy((value) => !value)} className="flex w-full items-center gap-3 border-t border-line px-4 py-3 text-left">
            <span className="grid size-10 place-items-center rounded-xl bg-raised text-muted">
              <Shield className="size-5" />
            </span>
            <span className="flex-1 font-semibold">{t(lang, "privacy")}</span>
            <ChevronRight className="size-4 text-muted" />
          </button>
          {privacy ? <p className="px-4 pb-4 text-sm text-muted">{t(lang, "disclaimer")}</p> : null}
        </div>

        <button type="button" onClick={logout} className="mt-6 flex min-h-14 w-full items-center justify-center gap-2 rounded-full bg-danger/15 font-semibold text-danger">
          <X className="size-5" />
          {t(lang, "logout")}
        </button>
        <button type="button" onClick={wipe} className="mt-3 flex min-h-14 w-full items-center justify-center gap-2 rounded-full bg-raised font-semibold text-gold">
          <Trash2 className="size-5" />
          {t(lang, "deleteAccount")}
        </button>
      </div>
    </SiteShell>
  );
}
