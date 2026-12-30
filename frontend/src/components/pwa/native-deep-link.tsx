"use client";

import { useEffect } from "react";

import { telegramSignInPath } from "@/features/mobile-app/utils/app-link";
import { isNativeAndroidApp } from "@/features/mobile-app/utils/native";

const TAKEN_KEY = "vizu_app_link";

interface Listener {
  remove: () => Promise<void> | void;
}

interface AppPlugin {
  getLaunchUrl?: () => Promise<{ url?: string } | undefined>;
  addListener?: (event: "appUrlOpen", cb: (e: { url: string }) => void) => Promise<Listener> | Listener;
}

/** Android app only: the bot's sign-in link tapped in Telegram opens the app, which would show its start page and lose the code. Each link is
 * taken once, because the link the app was started with stays readable after every page load. Renders nothing. */
export default function NativeDeepLink() {
  useEffect(() => {
    if (!isNativeAndroidApp()) return;
    const app = (window as unknown as { Capacitor?: { Plugins?: { App?: AppPlugin } } }).Capacitor?.Plugins?.App;
    if (!app) return;
    const open = (url: string | undefined) => {
      const path = telegramSignInPath(url, window.location.origin);
      if (!path) return;
      try {
        if (window.localStorage.getItem(TAKEN_KEY) === path) return;
        window.localStorage.setItem(TAKEN_KEY, path);
      } catch {
        return; // without storage the same link would be opened again and again
      }
      const samePage = window.location.pathname === "/login/telegram";
      window.location.assign(path);
      if (samePage) window.location.reload(); // only the fragment changed: start the card afresh
    };
    let handle: Listener | null = null;
    app.getLaunchUrl?.().then((launch) => open(launch?.url)).catch(() => undefined);
    Promise.resolve(app.addListener?.("appUrlOpen", (e) => open(e.url))).then((h) => { handle = h ?? null; }).catch(() => undefined);
    return () => {
      void handle?.remove();
    };
  }, []);

  return null;
}
