/** Pure helpers of the Prüfungen pages (unit-tested: tests/unit/teacher-exams.test.mjs). Only type imports — the module also runs under plain Node. */
import type { ExamKind, SectionStatus } from "./types";

type Translate = (key: string, vars?: Record<string, string | number>) => string;

/** Sprechen scheme "TEIL_V2" — the numbers the server enforces (backend multilevel_scoring.SPRECHEN_TEILE); the server validates every value again. */
export const SPEAKING_TEILE: readonly { key: string; max: number }[] = [
  { key: "1.1", max: 5 },
  { key: "1.2", max: 5 },
  { key: "2", max: 5 },
  { key: "3", max: 6 },
];
export const SPEAKING_RAW_MAX = 21;
export const SPEAKING_SCHEME = "TEIL_V2";

const LOCALES: Record<string, string> = { uz: "uz-UZ", de: "de-DE", en: "en-GB", ru: "ru-RU", tr: "tr-TR" };

/** "4", "4.5" or "4,5" → the number; an empty or non-numeric text → null. */
export function parsePoints(text: string): number | null {
  const s = text.trim().replace(",", ".");
  if (!/^-?\d+(\.\d+)?$/.test(s)) return null;
  const n = Number(s);
  return Number.isFinite(n) ? n : null;
}

export type PointsProblem = "EMPTY" | "INVALID" | "NEGATIVE" | "ABOVE_MAX" | "STEP";

/** What is wrong with the points typed for a Teil (null = fine): 0 … max in steps of 0.5. */
export function pointsProblem(text: string, max: number): PointsProblem | null {
  if (text.trim() === "") return "EMPTY";
  const n = parsePoints(text);
  if (n === null) return "INVALID";
  if (n < 0) return "NEGATIVE";
  if (n > max) return "ABOVE_MAX";
  if (Math.abs(n * 2 - Math.round(n * 2)) > 1e-9) return "STEP";
  return null;
}

/** The raw total of the four Teile; null until all four are valid (a missing Teil is never counted as 0). */
export function speakingRaw(inputs: Record<string, string>): number | null {
  let sum = 0;
  for (const { key, max } of SPEAKING_TEILE) {
    const text = inputs[key] ?? "";
    if (pointsProblem(text, max) !== null) return null;
    sum += parsePoints(text) as number;
  }
  return sum;
}

/** The official table entry of a raw score (index = raw × 2); null when the raw score is incomplete or the table is unknown. */
export function convertedFor(raw: number | null, table: readonly number[] | null | undefined): number | null {
  if (raw === null || !table) return null;
  const value = table[Math.round(raw * 2)];
  return typeof value === "number" ? value : null;
}

/** The form's start values: the points of an evaluation in the Teil scheme, else empty (a former result is never copied into the new Teile). */
export function initialPoints(teile: readonly { key: string; score: number | null }[], scheme: string | null | undefined): Record<string, string> {
  const out: Record<string, string> = {};
  for (const { key } of SPEAKING_TEILE) {
    const found = scheme === SPEAKING_SCHEME ? teile.find((t) => t.key === key) : undefined;
    out[key] = found?.score != null ? String(found.score) : "";
  }
  return out;
}

/** The request body of an evaluation: numbers, the optional notes only when filled in. */
export function evaluationBody(inputs: Record<string, string>, feedback: string, notes: Record<string, string>) {
  const points: Record<string, number> = {};
  for (const { key } of SPEAKING_TEILE) points[key] = parsePoints(inputs[key] ?? "") as number;
  const teilFeedback = Object.fromEntries(Object.entries(notes).map(([k, v]) => [k, v.trim()]).filter(([, v]) => v));
  return {
    points,
    feedback: feedback.trim() || null,
    teil_feedback: Object.keys(teilFeedback).length ? (teilFeedback as Record<string, string>) : null,
  };
}

/** "TEIL_ABOVE_MAX:1.1 — Teil 1.1 allows 0–5 …" → { code: "TEIL_ABOVE_MAX", teil: "1.1" }; null for a text without a code. */
export function parseServerError(message: string | null | undefined): { code: string; teil?: string } | null {
  const found = /^([A-Z][A-Z_]+)(?::([0-9.]+))?/.exec(message ?? "");
  return found ? { code: found[1], teil: found[2] } : null;
}

/** 4 → "4", 4.5 → "4,5" (de / uz), null → "—": a value that is not available is a dash, never 0. */
export function formatPoints(value: number | null | undefined, language = "de"): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return value.toLocaleString(LOCALES[language] ?? LOCALES.de, { maximumFractionDigits: 1 });
}

/** "52 / 75"; without a score "— / 75"; without a maximum just the score. */
export function formatScore(score: number | null | undefined, max: number | null | undefined, language = "de"): string {
  if (max === null || max === undefined) return formatPoints(score, language);
  return `${formatPoints(score, language)} / ${formatPoints(max, language)}`;
}

export function formatPercent(value: number | null | undefined, language = "de"): string {
  return value === null || value === undefined || Number.isNaN(value) ? "—" : `${formatPoints(value, language)} %`;
}

export type Tone = "muted" | "info" | "warning" | "success";

/** Colour of a status badge: grey = not started, blue = in progress, gold = waits for a person, green = evaluated, plain = submitted. */
export const STATUS_TONE: Record<SectionStatus, Tone> = {
  NOT_STARTED: "muted",
  IN_PROGRESS: "info",
  SUBMITTED: "muted",
  AWAITING_EVALUATION: "warning",
  EVALUATED: "success",
};

/** A result level in words, with the labels the student pages already use (Multilevel: B1 / B2 / C1 / "Unter B1" …, Goethe: "gut" …).
 * Nothing yet (no level, or the internal "PENDING" marker of an attempt that still waits for a person) → null: a missing result is not shown as one. */
export function resultLabel(t: Translate, kind: ExamKind, level: string | null | undefined): string | null {
  if (!level || level === "PENDING") return null;
  if (kind === "GOETHE_A1") return t(`goetheA1.grade${level}`);
  if (kind === "GOETHE_A2") return t(`goetheA2.grade${level}`);
  if (kind === "GOETHE_B1") return t(`goetheB1.grade${level}`);
  if (kind === "MULTILEVEL" && !/^[ABC][12]$/.test(level)) return t(`multilevelExam.level${level}`);
  return level;
}

/** The profile page of an attempt; `exam` brings the list back to the same exam type. */
export function attemptHref(attemptId: string, examKey: string): string {
  return `/teacher/pruefungen/${attemptId}?exam=${encodeURIComponent(examKey)}`;
}
