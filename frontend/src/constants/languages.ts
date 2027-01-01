import type { Language } from "@/store/language-store";

export interface LanguageOption {
  code: Language;
  name: string;
  flag: string;
  /** flag image in /public/flags */
  flagSrc: string;
  /** Intl locale for dates and numbers */
  locale: string;
}

export const languages: LanguageOption[] = [
  { code: "uz", name: "O'zbek", flag: "🇺🇿", flagSrc: "/flags/uz.svg", locale: "uz-UZ" },
  { code: "ru", name: "Русский", flag: "🇷🇺", flagSrc: "/flags/ru.svg", locale: "ru-RU" },
  { code: "de", name: "Deutsch", flag: "🇩🇪", flagSrc: "/flags/de.svg", locale: "de-DE" },
  { code: "en", name: "English", flag: "🇬🇧", flagSrc: "/flags/en.svg", locale: "en-GB" },
  { code: "tr", name: "Türkçe", flag: "🇹🇷", flagSrc: "/flags/tr.svg", locale: "tr-TR" },
];

export function localeFor(language: string): string {
  return languages.find((item) => item.code === language)?.locale ?? "de-DE";
}
