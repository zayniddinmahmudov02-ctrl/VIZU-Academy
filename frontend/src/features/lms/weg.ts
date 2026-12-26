import type { CSSProperties } from "react";

import type { CompetencyKind, WegSectionKey } from "./types";

/** "Mein Weg nach Deutschland" (course map + A4-sheet lesson view): pure helpers, no React components. */

/** The five level colours of the map design (owner's sample, 2026-12-24): blue, green, fire, burgundy, ink / violet. Only the map and the
 * A4 lesson view use them (`--lv`); the older lesson pages keep `level-theme.ts`. */
export const WEG_COLOR: Record<string, string> = { A1: "#1565d8", A2: "#16874a", B1: "#f26a00", B2: "#800f2f", C1: "#5b2a9d" };
export const WEG_LEVELS = ["A1", "A2", "B1", "B2", "C1"] as const;

export type WegSheet = "video" | "frage" | "wortschatz" | "wtest" | "grammatik" | "lesen" | "hoeren" | "schreiben" | "sprechen" | "natijalar" | "wiederholung";

/** Sheet order: A1 has no "Frage des Themas"; A2-C1 add it after Wortschatz (owner's rule). The Wortschatz test belongs to Wortschatz and stands right after it; the lesson view
 * hides it for a lesson without test sets. */
export function wegSheets(level: string | null | undefined): WegSheet[] {
  const base: WegSheet[] = ["video", "wortschatz", "wtest", "grammatik", "lesen", "hoeren", "schreiben", "sprechen", "natijalar"];
  if ((level ?? "").toUpperCase() === "A1") return base;
  base.splice(base.indexOf("wtest") + 1, 0, "frage");
  return base;
}

/** The existing competency that holds the tasks of a sheet (video / natijalar have none). */
export const SHEET_KIND: Partial<Record<WegSheet, CompetencyKind>> = {
  frage: "EINFUEHRUNG",
  wortschatz: "WORTSCHATZ",
  grammatik: "GRAMMATIK",
  lesen: "LESEN",
  hoeren: "HOEREN",
  schreiben: "SCHREIBEN",
  sprechen: "SPRECHEN",
};

export const SHEET_TITLE: Record<WegSheet, string> = {
  video: "Video dars",
  frage: "Frage des Themas",
  wortschatz: "Wortschatz",
  wtest: "Wortschatz-Test",
  grammatik: "Grammatik",
  lesen: "Lesen",
  hoeren: "Hören",
  schreiben: "Schreiben",
  sprechen: "Sprechen",
  natijalar: "Natijalar",
  wiederholung: "★ Wiederholung",
};

/** Points of the 100: Frage des Themas has none. */
export const SECTION_MAX: Record<WegSectionKey, number> = { video: 5, wortschatz: 10, grammatik: 15, lesen: 15, hoeren: 15, schreiben: 20, sprechen: 20 };

export const wegHref = (lessonId: string) => `/weg/${lessonId}`;

/** A Wiederholung (`W1` …) or the closing test (`Y`). It is not a lesson: it repeats lessons `from`…`after`, and its pages are the
 * "Wiederholung" sheet of lesson `after` (or `sheet`, where the closing test is part of that lesson itself). */
export interface WegUnit {
  id: string;
  from: number;
  after: number;
  final?: boolean;
  sheet?: WegSheet;
}

const units = (lessons: number, last: number, finalSheet?: WegSheet): WegUnit[] => [
  ...Array.from({ length: last / 3 }, (_, i) => ({ id: `W${i + 1}`, from: i * 3 + 1, after: i * 3 + 3 })),
  { id: "Y", from: 1, after: lessons, final: true, sheet: finalSheet },
];

/** As in the books' contents pages: a Wiederholung after every third lesson and a closing test after the last one (B2 has a 10th
 * Wiederholung for lessons 28-30 in front of its closing test: the Modelltest of lesson 30, which starts on its Lesen sheet). */
const WEG_UNITS: Record<string, WegUnit[]> = { A1: units(14, 12), A2: units(14, 12), B1: units(20, 18), B2: units(30, 30, "lesen"), C1: units(22, 21) };

export const wegUnits = (level: string | null | undefined): WegUnit[] => WEG_UNITS[(level ?? "").toUpperCase()] ?? [];

/** Levels whose lessons are book pages, so their units can be opened; the units of the other levels are listed as in preparation. */
export const WEG_BOOK_LEVELS: readonly string[] = ["A1", "A2", "B1", "B2", "C1"];

/** Levels whose classic `/lektion` pages are switched off (owner, 2026-12-26): they showed the old edition. Their lessons open on `/weg` only. */
export const CLASSIC_OFF_LEVELS: readonly string[] = ["A1", "A2", "B1"];
export const isClassicOff = (level: string | null | undefined) => CLASSIC_OFF_LEVELS.includes((level ?? "").toUpperCase());

export const unitQuery = (unit: WegUnit) => `?sheet=${unit.sheet ?? "wiederholung"}`;
export const unitHref = (lessonId: string, unit: WegUnit) => `${wegHref(lessonId)}${unitQuery(unit)}`;

export function wegColor(level: string | null | undefined): string {
  return WEG_COLOR[(level ?? "").toUpperCase()] ?? WEG_COLOR.A1;
}

export function wegStyle(level: string | null | undefined): CSSProperties {
  const color = wegColor(level);
  // `--accent-blue` makes the buttons / links of the reused lesson sections follow the level colour
  return { "--lv": color, "--c": color, "--accent-blue": color, "--accent-blue-hover": `color-mix(in srgb, ${color} 82%, black)` } as CSSProperties;
}

export interface Point {
  x: number;
  y: number;
}

/** Positions of the circles and the lesson dots along the road. `at(d)` gives the point at distance d (SVG getPointAtLength).
 * The road is cut into one stretch per level in proportion to its lesson count, with one dot per lesson, evenly spaced. A level's circle
 * stands where its stretch ends (the level is reached after its lessons); `start` is the "Start" circle in front of the first stretch. */
export function layoutRoad(total: number, counts: number[], at: (d: number) => Point, from = 0.05, to = 0.97, circleGap = 78, endGap = 78) {
  const sum = counts.reduce((a, b) => a + b, 0) || 1;
  const span = total * (to - from);
  let start = total * from;
  const startPoint = at(start);
  const levels: Point[] = [];
  const dots: Point[][] = [];
  counts.forEach((n) => {
    const len = (span * n) / sum;
    const first = start + circleGap;
    const last = Math.max(first, start + len - endGap); // a very short road keeps the order, the dots just crowd
    dots.push(Array.from({ length: n }, (_, i) => at(n === 1 ? first : first + ((last - first) * i) / (n - 1))));
    start += len;
    levels.push(at(start));
  });
  return { start: startPoint, levels, dots };
}
