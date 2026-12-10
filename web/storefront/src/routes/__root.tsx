import { createRootRoute, HeadContent, Outlet, Scripts } from "@tanstack/react-router";
import { AuthProvider } from "@/lib/auth/provider";
import { PreviewHostBridge } from "@/components/preview-host-bridge";
import { LangProvider } from "@/lib/i18n";
import { ThemeProvider } from "@/lib/theme";
import appCss from "../styles.css?url";

const APP_NAME = "ТАЧ ДОНАТОР | Донати бозиҳо дар Тоҷикистон";

export const Route = createRootRoute({
  head: () => ({
    meta: [
      { charSet: "utf-8" },
      { name: "viewport", content: "width=device-width, initial-scale=1" },
      { title: APP_NAME },
      {
        name: "description",
        content: "TAJ DONATOR (ТАЧ ДОНАТОР) — донати бозиҳо дар Тоҷикистон. Пополнение Free Fire, PUBG Mobile, Mobile Legends ва дигар бозиҳо. Быстрое и удобное пополнение игровых аккаунтов в Таджикистане.",
      },
      { name: "google-site-verification", content: "wjuEqeUHZlHVTZYe20mmVnUmiL2FtpMyg1CkK2R6xnc" },
      { name: "robots", content: "index, follow, max-image-preview:large" },
      { property: "og:site_name", content: "TAJ DONATOR | ТАЧ ДОНАТОР" },
      { property: "og:title", content: "TAJ DONATOR (ТАЧ ДОНАТОР) — Донати бозиҳо дар Тоҷикистон" },
      { property: "og:description", content: "Пополнение Free Fire, PUBG Mobile и других игр в Таджикистане." },
      { property: "og:type", content: "website" },
      { property: "og:image", content: "/logo.png" },
      { name: "twitter:card", content: "summary" },
      { name: "twitter:title", content: "TAJ DONATOR | ТАЧ ДОНАТОР" },
      { name: "twitter:description", content: "Донати бозиҳо дар Тоҷикистон." },
      { name: "theme-color", content: "#07110b" },
    ],
    links: [
      { rel: "icon", type: "image/png", href: "/logo.png" },
      { rel: "apple-touch-icon", href: "/logo.png" },
      { rel: "preconnect", href: "https://fonts.googleapis.com" },
      { rel: "preconnect", href: "https://fonts.gstatic.com", crossOrigin: "anonymous" },
      {
        rel: "stylesheet",
        href: "https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Unbounded:wght@500;600;700&display=swap",
      },
      { rel: "stylesheet", href: appCss },
      { rel: "manifest", href: "/__grok/manifest.webmanifest" },
      { rel: "apple-touch-icon", href: "/logo.png" },
    ],
  }),
  component: () => (
    <html lang="tg" suppressHydrationWarning>
      <head>
        <HeadContent />
      </head>
      <body>
        <PreviewHostBridge />
        <AuthProvider>
          <LangProvider>
            <ThemeProvider>
              <Outlet />
            </ThemeProvider>
          </LangProvider>
        </AuthProvider>
        <Scripts />
      </body>
    </html>
  ),
});
