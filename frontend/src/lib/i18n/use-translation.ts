"use client";

import { usePathname } from "next/navigation";

import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";
import { PLAY_TEXT_REPLACEMENTS } from "@/features/mobile-app/utils/play-build";
import { isAuthPage } from "@/lib/auth-redirect";
import { useLanguageStore } from "@/store/language-store";
import { extraTranslations } from "./translations-extra";
import { trTranslations } from "./translations-tr";
import { translations } from "./translations";

/** t("ns.key", vars): uz / de from translations.ts; en / ru from translations-extra.ts ([en, ru] per key); tr from
 * translations-tr.ts. A missing English or Russian text falls back to German, a missing Turkish one to English, a
 * missing key to the key itself. */
export function translate(language: string, path: string, vars?: Record<string, string | number>): string {
  const [ns, ...rest] = path.split(".");
  const key = rest.join("."); // keys may contain a dot (e.g. "err.GENERIC"); every older key has exactly one
  const entry = translations[ns]?.[key];
  let str: string | undefined;
  if (language === "en" || language === "ru") {
    const extra = extraTranslations[ns]?.[key];
    str = extra?.[language === "en" ? 0 : 1] || entry?.de;
  } else if (language === "tr") {
    str = trTranslations[ns]?.[key] || extraTranslations[ns]?.[key]?.[0] || entry?.de;
  } else {
    str = entry?.[language as "de" | "uz"];
  }
  str = str ?? path;
  if (vars) {
    for (const [name, value] of Object.entries(vars)) {
      str = str.replace(new RegExp(`\\{${name}\\}`, "g"), String(value));
    }
  }
  return str;
}

/** The student's chosen language; on the sign-in pages always Uzbek (owner 2026-11-29) — the stored choice is not changed. */
export function useTranslation() {
  const { language: chosen, setLanguage } = useLanguageStore();
  const language: typeof chosen = isAuthPage(usePathname()) ? "uz" : chosen;
  const play = usePlayBuild(); // Google Play build: no wording about buying (features/mobile-app/utils/play-build.ts)

  function t(path: string, vars?: Record<string, string | number>): string {
    return translate(language, play ? (PLAY_TEXT_REPLACEMENTS[path] ?? path) : path, vars);
  }

  return { t, language, setLanguage };
}
