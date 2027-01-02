/** Profile backgrounds, menu backgrounds and frames are STYLE TOKENS from the server (never raw CSS). This file is the only place that turns them into CSS, and it re-validates every value
 * (hex colours, bounded numbers) so a bad row can never inject a style. Pure functions: unit tests in tests/unit/coin-cosmetics.test.mjs. */
import type { CosmeticStyle } from "../services/coin-service";

const HEX = /^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/;

function colors(value: unknown, min: number, max: number): string[] | null {
  if (!Array.isArray(value) || value.length < min || value.length > max) return null;
  return value.every((c) => typeof c === "string" && HEX.test(c)) ? (value as string[]) : null;
}

/** The Shop categories that are looks, in the order the Shop shows them. */
export const COSMETIC_CATEGORIES = ["FRAME", "BACKGROUND", "MENU_BACKGROUND"];

/** The animated layer of a style: light sweep or diamond sparkles, null for none. */
export function cosmeticEffect(style: CosmeticStyle | null | undefined): "shine" | "diamond" | null {
  const effect = style?.effect;
  return effect === "shine" || effect === "diamond" ? effect : null;
}

/** WCAG relative luminance of a #rgb / #rrggbb colour. */
function luminance(hex: string): number {
  const full = hex.length === 4 ? hex.slice(1).replace(/./g, "$&$&") : hex.slice(1);
  const [r, g, b] = [0, 2, 4].map((i) => {
    const c = parseInt(full.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** The colour the item's name is written in on a white card: its middle colour, or its darkest one when the middle is too pale to read. */
export function accentColor(style: CosmeticStyle | null | undefined): string | null {
  const list = style ? colors(style.colors, 1, 3) : null;
  if (!list) return null;
  const middle = list[Math.floor(list.length / 2)];
  return luminance(middle) <= 0.3 ? middle : [...list].sort((a, b) => luminance(a) - luminance(b))[0];
}

/** CSS `background` of a BACKGROUND / MENU_BACKGROUND style, or null when the tokens are not valid. */
export function backgroundCss(style: CosmeticStyle | null | undefined): string | null {
  if (!style || (style.kind !== "solid" && style.kind !== "gradient")) return null;
  const list = colors(style.colors, 1, 3);
  if (!list) return null;
  if (style.kind === "solid" || list.length === 1) return list[0];
  const angle = Number.isFinite(style.angle) ? Math.min(360, Math.max(0, Math.round(style.angle as number))) : 135;
  return `linear-gradient(${angle}deg, ${list.join(", ")})`;
}

/** Text colour that stays readable on the background (`tone` is the background's tone). */
export function backgroundTone(style: CosmeticStyle | null | undefined): "light" | "dark" {
  return style && style.kind !== "ring" && style.tone === "light" ? "light" : "dark";
}

/** Inline style of a FRAME ring around a round avatar (conic gradient border, optional glow), or null when invalid. */
export function frameStyle(style: CosmeticStyle | null | undefined): { padding: number; background: string; boxShadow?: string } | null {
  if (!style || style.kind !== "ring") return null;
  const list = colors(style.colors, 2, 3);
  if (!list) return null;
  const width = Number.isFinite(style.width) ? Math.min(8, Math.max(2, Math.round(style.width as number))) : 4;
  return {
    padding: width,
    background: `conic-gradient(${[...list, list[0]].join(", ")})`,
    ...(style.glow ? { boxShadow: `0 0 10px 1px ${list[0]}99` } : {}),
  };
}
