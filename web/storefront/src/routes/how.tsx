import { createFileRoute, Link } from "@tanstack/react-router";
import { SiteShell } from "@/components/site-shell";
import { FAQS, t, useLang } from "@/lib/i18n";

export const Route = createFileRoute("/how")({ component: HowPage });

function HowPage() {
  const { lang } = useLang();
  const steps = [
    { n: "01", title: t(lang, "step1t"), body: t(lang, "step1d") },
    { n: "02", title: t(lang, "step2t"), body: t(lang, "step2d") },
    { n: "03", title: t(lang, "step3t"), body: t(lang, "step3d") },
    { n: "04", title: t(lang, "step4t"), body: t(lang, "step4d") },
  ];

  return (
    <SiteShell>
      <div className="mx-auto max-w-3xl px-4 py-10">
        <h1 className="font-display text-4xl font-semibold">{t(lang, "howTitle")}</h1>
        <p className="mt-3 text-muted">{t(lang, "howLead")}</p>
        <ol className="mt-8 space-y-3">
          {steps.map((step) => (
            <li key={step.n} className="flex gap-4 rounded-3xl bg-surface p-5 shadow-card">
              <span className="font-display text-gold">{step.n}</span>
              <div>
                <h2 className="font-display text-xl font-semibold">{step.title}</h2>
                <p className="mt-1 text-sm text-muted">{step.body}</p>
              </div>
            </li>
          ))}
        </ol>
        <h2 className="mt-12 font-display text-3xl font-semibold">{t(lang, "faqTitle")}</h2>
        <div className="mt-4 divide-y divide-line rounded-3xl bg-surface px-5 shadow-card">
          {FAQS[lang].map((item) => (
            <details key={item.q} className="group py-4">
              <summary className="cursor-pointer list-none font-semibold [&::-webkit-details-marker]:hidden">
                {item.q}
              </summary>
              <p className="mt-2 text-sm text-muted">{item.a}</p>
            </details>
          ))}
        </div>
        <Link
          to="/games"
          search={{ q: "", cat: "all" }}
          className="mt-8 inline-flex min-h-12 items-center rounded-2xl bg-gold px-5 font-semibold text-ink"
        >
          {t(lang, "catalogCta")}
        </Link>
      </div>
    </SiteShell>
  );
}
