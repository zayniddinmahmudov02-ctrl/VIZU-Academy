// Goethe A2 Modelltests: display helpers. All scores come from the server (backend services/mock_exam/goethe_a2.py).
import type { ExamSection } from "../types/multilevel-exam.types";

/** the order of the real Goethe A2 exam (and of the owner's brief) */
export const GOETHE_A2_ORDER: ExamSection[] = ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"];

export function inGoetheA2Order<T extends { type: ExamSection }>(sections: T[]): T[] {
  return [...sections].sort((a, b) => GOETHE_A2_ORDER.indexOf(a.type) - GOETHE_A2_ORDER.indexOf(b.type));
}

/** Schreiben: the minimum words of a task (the task's `word_limit`) → its maximum (SMS 20–30, e-mail 30–40) */
export const A2_MAX_WORDS: Record<number, number> = { 20: 30, 30: 40 };

export function gradeToneA2(level: string | null | undefined): string {
  if (level === "SEHR_GUT" || level === "GUT") return "bg-success/15 text-success";
  if (level === "BEFRIEDIGEND" || level === "BESTANDEN") return "bg-accent-blue/15 text-accent-blue";
  if (level === "NICHT_BESTANDEN") return "bg-danger/15 text-danger";
  return "bg-surface-hover text-text-muted";
}
