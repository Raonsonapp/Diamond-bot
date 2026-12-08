import { createFileRoute } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { SiteShell } from "@/components/site-shell";
import { t, useLang } from "@/lib/i18n";

export const Route = createFileRoute("/support")({ component: SupportPage });

function SupportPage() {
  const { lang } = useLang();
  const [name, setName] = useState("");
  const [message, setMessage] = useState("");
  const [sent, setSent] = useState(false);

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    const ticket = {
      name: name.trim(),
      message: message.trim(),
      at: new Date().toISOString(),
    };
    const raw = localStorage.getItem("taj-donator-tickets");
    const prev = raw ? (JSON.parse(raw) as unknown[]) : [];
    localStorage.setItem("taj-donator-tickets", JSON.stringify([ticket, ...prev].slice(0, 20)));
    setSent(true);
    setName("");
    setMessage("");
  }

  return (
    <SiteShell>
      <div className="mx-auto grid max-w-5xl gap-8 px-4 py-10 md:grid-cols-[1fr_0.8fr]">
        <div>
          <h1 className="font-display text-4xl font-semibold">{t(lang, "supportTitle")}</h1>
          <p className="mt-3 text-muted">{t(lang, "supportLead")}</p>
          <form onSubmit={onSubmit} className="mt-8 space-y-4">
            <div>
              <label htmlFor="name" className="text-sm font-medium">
                {t(lang, "name")}
              </label>
              <input
                id="name"
                required
                value={name}
                onChange={(event) => setName(event.target.value)}
                className="mt-2 min-h-12 w-full rounded-xl border border-line bg-surface px-3"
              />
            </div>
            <div>
              <label htmlFor="message" className="text-sm font-medium">
                {t(lang, "message")}
              </label>
              <textarea
                id="message"
                required
                minLength={8}
                value={message}
                onChange={(event) => setMessage(event.target.value)}
                className="mt-2 min-h-32 w-full rounded-xl border border-line bg-surface px-3 py-3"
              />
            </div>
            <button type="submit" className="min-h-12 rounded-2xl bg-gold px-6 font-semibold text-ink">
              {t(lang, "send")}
            </button>
            {sent ? <p className="text-sm text-gold">{t(lang, "sent")}</p> : null}
          </form>
        </div>
        <aside className="h-fit rounded-3xl bg-surface p-5 shadow-card">
          <p className="text-sm text-muted">{t(lang, "hours")}</p>
          <p className="mt-4 font-display text-xl font-semibold">{t(lang, "channel")}</p>
          <p className="mt-1 text-gold">@tajdonator</p>
          <p className="mt-6 text-sm text-muted">{t(lang, "disclaimer")}</p>
        </aside>
      </div>
    </SiteShell>
  );
}
