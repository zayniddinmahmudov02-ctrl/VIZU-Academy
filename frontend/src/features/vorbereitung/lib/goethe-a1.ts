// Goethe A1 Modelltests: display helpers. All scores come from the server (backend services/mock_exam/goethe_a1.py).
import type { ExamSection, ResultLevel } from "../types/multilevel-exam.types";

/** the order of the real exam */
export const GOETHE_ORDER: ExamSection[] = ["HOEREN", "LESEN", "SCHREIBEN", "SPRECHEN"];

export function inGoetheOrder<T extends { type: ExamSection }>(sections: T[]): T[] {
  return [...sections].sort((a, b) => GOETHE_ORDER.indexOf(a.type) - GOETHE_ORDER.indexOf(b.type));
}

export function gradeTone(level: ResultLevel | null | undefined): string {
  if (level === "SEHR_GUT" || level === "GUT") return "bg-success/15 text-success";
  if (level === "BEFRIEDIGEND") return "bg-accent-blue/15 text-accent-blue";
  if (level === "NICHT_BESTANDEN") return "bg-danger/15 text-danger";
  return "bg-surface-hover text-text-muted";
}

/** 10.5 → "10,5" */
export function points(value: number | null | undefined): string {
  return value === null || value === undefined ? "—" : String(value).replace(".", ",");
}
