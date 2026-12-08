import { Link } from "@tanstack/react-router";
import { ShoppingCart } from "lucide-react";
import { useState } from "react";
import type { Game, Pack } from "@/lib/catalog";
import { addCart } from "@/lib/cart";
import { t, useLang } from "@/lib/i18n";
import { money, type PayMethod } from "@/lib/orders";

const METHODS: PayMethod[] = ["alif", "eskhata", "dcity", "spitamen"];

function validatePlayer(game: Game, value: string, lang: "tg" | "ru" | "en" | "uz"): string | null {
  const trimmed = value.trim();
  if (game.needsLogin) {
    if (!/^[A-Za-z0-9_]{3,32}$/.test(trimmed)) return t(lang, "loginError");
    return null;
  }
  if (game.slug === "brawl" || game.slug === "coc") {
    const tag = trimmed.replace(/^#/, "");
    if (!/^[A-Za-z0-9]{3,14}$/.test(tag)) return t(lang, "tagError");
    return null;
  }
  if (!/^\d{5,16}$/.test(trimmed)) return t(lang, "idError");
  return null;
}

export function Checkout({ game }: { game: Game }) {
  const { lang } = useLang();
  const [activeStep, setActiveStep] = useState<1 | 2 | 3>(1);
  const [packId, setPackId] = useState(game.packs.find((pack) => pack.tag === "best")?.id ?? game.packs[0]?.id ?? "");
  const [kind, setKind] = useState<"all" | "gem" | "voucher" | "pass" | "level">("all");
  const [playerId, setPlayerId] = useState("");
  const [zone, setZone] = useState("");
  const [server, setServer] = useState(game.servers?.[0] ?? "");
  const [method, setMethod] = useState<PayMethod>("alif");
  const [nickname, setNickname] = useState("");
  const [checkedFor, setCheckedFor] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [orderId, setOrderId] = useState("");
  const [copied, setCopied] = useState(false);
  const [note, setNote] = useState("");

  const pack: Pack | undefined = game.packs.find((item) => item.id === packId);
  const visible = game.packs.filter((item) => kind === "all" || (item.kind ?? "gem") === kind);
  const filters = [
    { id: "all" as const, label: t(lang, "all") },
    { id: "gem" as const, label: t(lang, "filterGem") },
    { id: "voucher" as const, label: t(lang, "filterVoucher") },
    { id: "pass" as const, label: t(lang, "filterPass") },
    { id: "level" as const, label: t(lang, "filterLevel") },
  ];
  const playerSnapshot = `${playerId.trim()}|${zone.trim()}|${server}`;
  const stepOneDone = Boolean(pack) && activeStep > 1;
  const stepTwoDone = Boolean(nickname) && checkedFor === playerSnapshot && activeStep > 2;
  const steps = [
    { n: "1", label: t(lang, "stepPack"), on: activeStep === 1, done: stepOneDone },
    { n: "2", label: t(lang, "stepId"), on: activeStep === 2, done: stepTwoDone },
    { n: "3", label: t(lang, "stepBuy"), on: activeStep === 3, done: false },
  ];

  async function checkNick() {
    const issue = validatePlayer(game, playerId, lang);
    if (issue) {
      setError(issue);
      setNickname("");
      setCheckedFor("");
      return;
    }
    if (game.needsZone && !/^\\d{3,6}$/.test(zone.trim())) {
      setError(t(lang, "zoneError"));
      return;
    }
    if (game.servers && !server) {
      setError(t(lang, "serverError"));
      return;
    }
    if (!["freefire", "ffid"].includes(game.slug)) {
      setError(lang === "tg" ? "Санҷиши ин бозӣ тавассути FazerCards ҳоло дастгирӣ намешавад." : "Проверка ID для этой игры пока не подключена.");
      setNickname("");
      setCheckedFor("");
      return;
    }
    setError("");
    setNickname("");
    setCheckedFor("");
    setBusy(true);
    const snapshot = `${playerId.trim()}|${zone.trim()}|${server}`;
    try {
      const response = await fetch("/api/v1/player/validate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
        body: JSON.stringify({ game: game.slug, player_id: playerId.trim() }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok || data.valid !== true) {
        throw new Error(data.message || (response.status === 404
          ? (lang === "tg" ? "ID ёфт нашуд. Рақами воридкардаро санҷед." : "ID не найден. Проверьте введённый номер.")
          : (lang === "tg" ? "Санҷиши никнейм муваққатан дастнорас аст." : "Проверка никнейма временно недоступна.")));
      }
      const resolvedName = String(data.player_name || "").trim();
      if (!resolvedName) {
        throw new Error(lang === "tg" ? "ID тасдиқ шуд, аммо сервер никнеймро барнагардонд. Баъдтар такрор кунед." : "ID подтверждён, но сервер не вернул никнейм. Попробуйте позже.");
      }
      setNickname(resolvedName);
      setCheckedFor(snapshot);
      setActiveStep(3);
    } catch (err) {
      setError(err instanceof Error ? err.message : (lang === "tg" ? "Хатои пайвастшавӣ ба сервер." : "Ошибка соединения с сервером."));
    } finally {
      setBusy(false);
    }
  }

  async function confirm() {
    if (!pack) {
      setError(t(lang, "needPack"));
      return;
    }
    const snapshot = `${playerId}|${zone}|${server}`;
    if (!nickname || checkedFor !== snapshot) {
      setError(t(lang, "needCheck"));
      return;
    }
    setOrderId("bot");
    setError("");
  }

  if (orderId && pack) {
    return (
      <aside className="glass-card mt-4 p-5">
        <p className="text-sm font-semibold text-gold">{t(lang, "openBot")}</p>
        <h2 className="mt-2 font-display text-2xl font-semibold">{playerId.trim()}</h2>
        <p className="mt-3 text-sm text-muted">{t(lang, "realOrder")}</p>
        <dl className="mt-5 space-y-2 text-sm">
          <div className="flex justify-between gap-3">
            <dt className="text-muted">{game.name}</dt>
            <dd className="font-medium">
              {pack.amount} {pack.unit}
            </dd>
          </div>
          <div className="flex justify-between gap-3">
            <dt className="text-muted">{nickname}</dt>
            <dd className="tabular-nums">{playerId.trim()}</dd>
          </div>
          <div className="flex justify-between gap-3">
            <dt className="text-muted">{t(lang, "somoni")}</dt>
            <dd className="tabular-nums font-semibold text-gold">{money(pack.price)}</dd>
          </div>
        </dl>
        <a
          href="https://t.me/FF_MARGEDAR_BOT"
          target="_blank"
          rel="noreferrer"
          className="mt-5 flex min-h-12 w-full items-center justify-center rounded-2xl bg-gold font-semibold text-ink"
        >
          {t(lang, "openBot")}
        </a>
        <a
          href="https://mahmadmurodov-ff-margedar-bot.hf.space"
          target="_blank"
          rel="noreferrer"
          className="mt-3 flex min-h-12 items-center justify-center rounded-2xl bg-raised font-medium"
        >
          {t(lang, "botServer")}
        </a>
        <button
          type="button"
          onClick={() => {
            setOrderId("");
            setCopied(false);
          }}
          className="mt-2 min-h-11 w-full text-sm text-muted"
        >
          {t(lang, "another")}
        </button>
      </aside>
    );
  }

  return (
    <section className="mt-4 space-y-4">
      <div className="grid grid-cols-3 gap-2">
        {steps.map((step) => (
          <button
            type="button"
            key={step.n}
            onClick={() => {
              if (step.n === "1") setActiveStep(1);
              if (step.n === "2" && pack) setActiveStep(2);
              if (step.n === "3" && nickname && checkedFor === `${playerId}|${zone}|${server}`) setActiveStep(3);
            }}
            disabled={(step.n === "2" && !pack) || (step.n === "3" && !nickname)}
            className={`glass-chip flex min-h-12 items-center justify-center gap-2 rounded-2xl text-sm font-semibold transition ${step.on ? "border-emerald-300/70 bg-emerald-400 text-[#04130b] shadow-[0_0_22px_rgba(53,229,139,.22)]" : step.done ? "border-emerald-400/50 bg-emerald-500/15 text-emerald-300 shadow-[0_0_18px_rgba(53,229,139,.12)]" : "text-muted"} disabled:opacity-40`}
          >
            <span className={`grid size-6 place-items-center rounded-full text-xs font-black ${step.done ? "bg-emerald-400 text-[#04130b] shadow-[0_0_12px_rgba(53,229,139,.35)]" : step.on ? "bg-[#04130b]/10 text-[#04130b]" : "bg-white/10"}`}>{step.done ? "✓" : step.n}</span>{step.label}
          </button>
        ))}
      </div>

      {activeStep === 1 ? (
        <>
          <div className="flex gap-2 overflow-x-auto pb-1">
            {filters.map((item) => (
              <button key={item.id} type="button" onClick={() => setKind(item.id)}
                className={`glass-chip shrink-0 rounded-full px-4 py-2 text-sm font-semibold ${kind === item.id ? "border-gold/60 text-gold" : "text-muted"}`}>
                {item.label}
              </button>
            ))}
          </div>
          <div className="flex items-end justify-between">
            <h2 className="font-display text-2xl font-semibold">{kind === "level" ? t(lang, "filterLevel") : t(lang, "products")}</h2>
            <p className="text-sm text-muted">{visible.length} {t(lang, "pieces")}</p>
          </div>
          {visible.length === 0 ? <p className="text-sm text-muted">{t(lang, "filterEmpty")}</p> : null}
          <div className="grid grid-cols-2 gap-3">
            {visible.map((item) => {
              const selected = item.id === packId;
              return (
                <button key={item.id} type="button"
                  onClick={() => { setPackId(item.id); setError(""); setActiveStep(2); }}
                  className={`glass-card relative min-h-40 overflow-hidden p-4 text-left ${selected ? "border-gold/70 shadow-card-hover" : ""}`}>
                  {game.slug === "freefire" ? <img src="https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Banner_Free_Fire.png" alt="" className="pointer-events-none absolute inset-0 size-full object-cover opacity-65" /> : null}
                  <span className="pointer-events-none absolute inset-0 bg-gradient-to-br from-[#04130b]/85 via-[#04130b]/60 to-[#04130b]/90" />
                  {item.tag ? <span className="absolute top-3 right-3 rounded-md bg-danger px-2 py-0.5 text-xs font-bold text-ink">{item.tag === "best" ? t(lang, "deal") : t(lang, "hit")}</span> : null}
                  <span className="relative block font-display text-3xl font-bold tabular-nums">{item.kind === "level" ? `Level ${item.amount}` : item.amount}</span>
                  <span className="relative block text-xs text-muted">{item.kind === "level" ? game.name : item.unit}</span>
                  <span className="relative mt-6 block text-sm font-bold tabular-nums">{money(item.price)} TJS</span>
                  <span className="relative mt-2 inline-flex rounded-full bg-gold px-3 py-1 text-xs font-bold text-ink">{selected ? t(lang, "stepId") : t(lang, "checkout")}</span>
                </button>
              );
            })}
          </div>
        </>
      ) : null}

      {activeStep === 2 ? (
        <div className="glass-card relative overflow-hidden p-4 sm:p-5">
          <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,rgba(255,181,71,.16),transparent_55%)]" />
          <div className="relative">
            {pack ? <div className="mb-4 flex items-center justify-between rounded-2xl border border-white/10 bg-white/[.06] p-3 backdrop-blur-xl">
              <div><p className="text-xs text-muted">{game.name}</p><p className="font-semibold">{pack.amount} {pack.unit}</p></div>
              <p className="text-lg font-bold text-gold">{money(pack.price)} TJS</p>
            </div> : null}
            <h2 className="font-display text-xl font-semibold">{game.needsLogin ? t(lang, "playerLogin") : t(lang, "playerId")}</h2>
            <p className="mt-1 text-sm text-muted">{t(lang, "idHint")}</p>
            <label className="mt-4 block text-sm font-semibold" htmlFor="player">{game.needsLogin ? t(lang, "playerLogin") : t(lang, "playerId")}</label>
            <input id="player" value={playerId} onChange={(event) => { setPlayerId(event.target.value); setNickname(""); setCheckedFor(""); }}
              autoComplete="off" placeholder={game.needsLogin ? "PlayerName" : "1234567890"}
              className="glass-chip mt-2 min-h-14 w-full rounded-2xl px-4 text-base font-semibold text-fg outline-none focus:border-gold" />
            {game.needsZone ? <>
              <label className="mt-4 block text-sm font-semibold" htmlFor="zone">{t(lang, "zone")}</label>
              <input id="zone" value={zone} inputMode="numeric" onChange={(event) => { setZone(event.target.value); setNickname(""); setCheckedFor(""); }}
                className="glass-chip mt-2 min-h-14 w-full rounded-2xl px-4 text-fg" />
            </> : null}
            {game.servers ? <>
              <label className="mt-4 block text-sm font-semibold" htmlFor="server">{t(lang, "server")}</label>
              <select id="server" value={server} onChange={(event) => { setServer(event.target.value); setNickname(""); setCheckedFor(""); }}
                className="glass-chip mt-2 min-h-14 w-full rounded-2xl px-4 text-fg">
                {game.servers.map((name) => <option key={name} value={name}>{name}</option>)}
              </select>
            </> : null}
            <button type="button" onClick={checkNick} disabled={busy || !playerId.trim()}
              className="mt-4 min-h-14 w-full rounded-2xl border border-gold/50 bg-gradient-to-r from-amber-300 to-orange-400 font-bold text-ink shadow-[0_8px_28px_rgba(255,181,71,.18)] disabled:opacity-50">
              {busy ? t(lang, "checking") : t(lang, "check")}
            </button>
            {nickname ? <div className="mt-4 rounded-2xl border border-emerald-400/25 bg-emerald-500/10 p-4 backdrop-blur-xl">
              <p className="text-xs font-semibold text-emerald-300">{t(lang, "found")}</p>
              <p className="mt-1 text-lg font-bold">{nickname}</p>
              <p className="mt-1 text-xs text-muted">{playerId} · {t(lang, "sample")}</p>
            </div> : null}
            {error ? <p className="mt-3 text-sm text-danger">{error}</p> : null}
            <div className="mt-4 flex gap-2">
              <button type="button" onClick={() => setActiveStep(1)} className="glass-chip min-h-12 flex-1 rounded-xl font-semibold">{t(lang, "back")}</button>
              <button type="button" disabled={!nickname || checkedFor !== `${playerId}|${zone}|${server}`}
                onClick={() => { setError(""); setActiveStep(3); }}
                className="min-h-12 flex-1 rounded-xl bg-gold font-bold text-ink disabled:opacity-40">{t(lang, "stepBuy")}</button>
            </div>
          </div>
        </div>
      ) : null}

      {activeStep === 3 ? (
        <div className="glass-card p-4 sm:p-5">
          <h2 className="font-display text-xl font-semibold">{t(lang, "stepBuy")}</h2>
          <div className="mt-4 space-y-3 rounded-2xl border border-white/10 bg-white/[.05] p-4">
            <div className="flex justify-between gap-3"><span className="text-muted">{game.name}</span><strong>{pack?.amount} {pack?.unit}</strong></div>
            <div className="flex justify-between gap-3"><span className="text-muted">{t(lang, "found")}</span><strong>{nickname}</strong></div>
            <div className="flex justify-between gap-3"><span className="text-muted">{t(lang, "playerId")}</span><strong>{playerId}</strong></div>
            <div className="flex justify-between gap-3 border-t border-white/10 pt-3"><span className="font-semibold">{t(lang, "somoni")}</span><strong className="text-xl text-gold">{pack ? money(pack.price) : "—"} TJS</strong></div>
          </div>
          <p className="mt-4 text-sm font-semibold">{t(lang, "payWith")}</p>
          <div className="mt-2 grid grid-cols-2 gap-2">
            {METHODS.map((item) => <button key={item} type="button" onClick={() => setMethod(item)}
              className={`glass-chip min-h-12 rounded-xl text-sm font-semibold ${method === item ? "border-gold bg-gold/15 text-gold" : "text-fg"}`}>{t(lang, item)}</button>)}
          </div>
          {error ? <p className="mt-3 text-sm text-danger">{error}</p> : null}
          <div className="mt-4 flex gap-2">
            <button type="button" onClick={() => setActiveStep(2)} className="glass-chip min-h-12 flex-1 rounded-xl font-semibold">{t(lang, "back")}</button>
            <button type="button" onClick={() => void confirm()} className="min-h-12 flex-1 rounded-xl bg-gold font-bold text-ink">{t(lang, "confirm")}</button>
          </div>
        </div>
      ) : null}
      {note ? <p className="text-sm font-semibold text-gold">{note}</p> : null}
    </section>
  );
}
