import type { CSSProperties } from "react";

/** The one place of the five level colours (owner's table, 2026-12-24): `main` = buttons / headings, `soft` = light page background.
 * Nothing else in the code base spells these hex values. */
export const LEVEL_THEME = {
  A1: { main: "#2F6BE0", soft: "#EEF4FF" },
  A2: { main: "#2E9E5B", soft: "#EDF9F1" },
  B1: { main: "#E06A1F", soft: "#FFF3E8" },
  B2: { main: "#B8324F", soft: "#FDF0F3" },
  C1: { main: "#7C4DCC", soft: "#F4EFFD" },
} as const;

export type ThemedLevel = keyof typeof LEVEL_THEME;

/** Inline CSS variables for a lesson page: `--accent-blue` (so every existing accent button / heading / link follows the level colour),
 * its hover shade and `--level-soft` (used by `.level-soft-bg`). Unknown level -> no override (the site's default blue). */
export function levelThemeStyle(level: string | null | undefined): CSSProperties | undefined {
  const theme = LEVEL_THEME[(level ?? "").toUpperCase() as ThemedLevel];
  if (!theme) return undefined;
  return {
    "--accent-blue": theme.main,
    "--accent-blue-hover": `color-mix(in srgb, ${theme.main} 82%, black)`,
    "--level-soft": theme.soft,
  } as CSSProperties;
}
