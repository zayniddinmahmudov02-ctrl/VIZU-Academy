/** Which interface language a signed-in account and a device agree on (pure, unit-tested). */

import type { Language } from "@/store/language-store";

/** A device where nobody chose a language takes over a choice stored in the account. "uz" is the site's default and
 * "de" was the old one (nobody chose it on purpose), so neither is taken over. */
export function languageToAdopt(chosenOnDevice: boolean, saved: string): Language | null {
  if (chosenOnDevice) return null;
  return saved === "ru" || saved === "en" || saved === "tr" ? saved : null;
}

/** The language to store in the account, or null when it already holds the one in use. */
export function languageToSave(inUse: Language, saved: string): Language | null {
  return inUse === saved ? null : inUse;
}
