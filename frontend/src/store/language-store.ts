import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

export type Language = "uz" | "ru" | "de" | "en" | "tr";

/** Menu order (owner 2027-01-01): Uzbek, Russian, German, English, Turkish. */
export const LANGUAGE_CODES: Language[] = ["uz", "ru", "de", "en", "tr"];

/** The site's language until the visitor chooses another one. */
export const DEFAULT_LANGUAGE: Language = "uz";

export function isLanguage(value: unknown): value is Language {
  return typeof value === "string" && (LANGUAGE_CODES as string[]).includes(value);
}

interface LanguageState {
  language: Language;

  setLanguage: (language: Language) => void;
}

export const useLanguageStore = create<LanguageState>()(
  persist(
    (set) => ({
      language: DEFAULT_LANGUAGE,

      setLanguage: (language) => set({ language }),
    }),
    {
      name: "vizu-language",
      storage: createJSONStorage(() => localStorage),
      skipHydration: true,
    },
  ),
);
