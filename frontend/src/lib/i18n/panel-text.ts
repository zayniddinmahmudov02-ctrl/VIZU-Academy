/** Pure lookup behind tx() (unit-tested). An entry is [uz, ru, en, tr] and, when the source itself is not German,
 * the German text as a fifth value. */

export type PanelEntry = [string, string, string, string, string?];
export type PanelDictionary = Record<string, PanelEntry>;

const COLUMN: Record<string, number> = { uz: 0, ru: 1, en: 2, tr: 3, de: 4 };

export function translatePanel(dictionary: PanelDictionary, language: string, source: string): string {
  const entry = dictionary[source];
  if (!entry) return source;
  if (language === "de") return entry[4] ?? source;
  return entry[COLUMN[language]] || entry[2] || source;
}

/** Like React's rendering of the same values: nothing for null, undefined and booleans. */
export function fillTemplate(text: string, values: unknown[]): string {
  return text.replace(/\{(\d+)\}/g, (all, index) => {
    const value = values[Number(index)];
    return value === null || value === undefined || typeof value === "boolean" ? "" : String(value);
  });
}
