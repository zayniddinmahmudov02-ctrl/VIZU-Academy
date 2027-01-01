import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import { ThemeProvider } from "next-themes";
import "./globals.css";

import { BRAND_ICONS } from "@/constants/brand";
import QueryProvider from "@/providers/query-provider";
import LanguageProvider from "@/providers/language-provider";
import NativeAppUpdate from "@/components/pwa/native-app-update";
import ServiceWorkerRegistration from "@/components/pwa/service-worker-registration";
import NativeBackButton from "@/components/pwa/native-back-button";
import NativeDeepLink from "@/components/pwa/native-deep-link";
import NetworkStatus from "@/components/pwa/network-status";
import TelegramWebAppInit from "@/components/telegram/telegram-webapp-init";
import TelegramWebAppScript from "@/components/telegram/telegram-webapp-script";
import { ASSET_RECOVERY_SCRIPT } from "@/components/pwa/asset-recovery-script";
import { INTRO_BOOT_SCRIPT } from "@/features/intro/intro-boot";

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://vizu-deutsch.com"),
  title: "VIZU DEUTSCH",
  description: "Lerne Deutsch. Überall. Jederzeit. — German Learning Platform",
  applicationName: "VIZU DEUTSCH",
  // No explicit `manifest:` field here — src/app/manifest.ts (the App
  // Router file convention) already auto-injects the <link
  // rel="manifest"> tag; setting both was redundant (verified: Next
  // only ever renders one <link rel="manifest"> either way, but there's
  // no reason to carry two sources of truth for the same URL).
  appleWebApp: {
    capable: true,
    statusBarStyle: "black-translucent",
    title: "VIZU DEUTSCH",
  },
  // Next 16.2.10's `appleWebApp.capable` only emits the generic
  // <meta name="mobile-web-app-capable">, NOT the traditional
  // <meta name="apple-mobile-web-app-capable"> older iOS/Safari
  // versions specifically look for (confirmed by reading
  // node_modules/next/dist/lib/metadata/metadata.js directly — this is
  // the framework's own behavior, not a misconfiguration on our side).
  // Added via `other` since Metadata's typed API has no field for it.
  other: {
    "apple-mobile-web-app-capable": "yes",
  },
  // Official logo (constants/brand.ts); /favicon.ico comes from the src/app/favicon.ico file convention.
  icons: {
    icon: [
      { url: BRAND_ICONS.favicon32, sizes: "32x32", type: "image/png" },
      { url: BRAND_ICONS.icon192, sizes: "192x192", type: "image/png" },
    ],
    apple: [{ url: BRAND_ICONS.appleTouch, sizes: "180x180", type: "image/png" }],
  },
};

// viewport-fit=cover is required for env(safe-area-inset-*) to resolve
// to real values on iOS (notch/Dynamic Island/home indicator) instead
// of 0 — see globals.css for the actual safe-area padding rules.
export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: "#0e1834",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="uz" className={inter.variable} suppressHydrationWarning>
      <head>
        {/* first visit (no service worker yet): build files that fail at the network level are requested again */}
        <script dangerouslySetInnerHTML={{ __html: ASSET_RECOVERY_SCRIPT }} />
        {/* decides before the first paint whether a guest on "/" gets the opening screen (no flash of the page behind) */}
        <script dangerouslySetInnerHTML={{ __html: INTRO_BOOT_SCRIPT }} />
      </head>
      <body>
        <ThemeProvider attribute="class" defaultTheme="system" enableSystem>
          <QueryProvider>
            <LanguageProvider>
              {children}
              {/* Android app (Capacitor) only: offers a newer APK; renders nothing in browsers */}
              <NativeAppUpdate />
              {/* Android app only: back button (dialog first, start page = press twice to close) */}
              <NativeBackButton />
              {/* Android app only: the Telegram sign-in link opened from outside */}
              <NativeDeepLink />
              {/* every platform: a connection that drops while a page is open */}
              <NetworkStatus />
            </LanguageProvider>
          </QueryProvider>
        </ThemeProvider>
        <ServiceWorkerRegistration />
        {/* Telegram Mini App SDK — a plain <script>, not an npm package
            (see lib/telegram/webapp.ts). afterInteractive: doesn't block
            first paint; its onLoad (wired in TelegramWebAppScript) is
            what lets waitForTelegramWebApp() know the SDK has actually
            finished loading, instead of every caller guessing with a
            single synchronous check. Every accessor already handles
            window.Telegram being undefined regardless (ad-blocked,
            failed to load, or just an ordinary browser tab). */}
        <TelegramWebAppScript />
        <TelegramWebAppInit />
      </body>
    </html>
  );
}
