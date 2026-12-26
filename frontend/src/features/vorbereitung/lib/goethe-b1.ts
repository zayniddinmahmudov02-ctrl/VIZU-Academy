// Goethe B1 Modelltests: display helpers. All scores come from the server (backend services/mock_exam/goethe_b1.py).
import type { ExamSection } from "../types/multilevel-exam.types";

/** the order of the book and of the exam overview */
export const GOETHE_B1_ORDER: ExamSection[] = ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"];

export function inGoetheB1Order<T extends { type: ExamSection }>(sections: T[]): T[] {
  return [...sections].sort((a, b) => GOETHE_B1_ORDER.indexOf(a.type) - GOETHE_B1_ORDER.indexOf(b.type));
}

export function gradeToneB1(level: string | null | undefined): string {
  if (level === "SEHR_GUT" || level === "GUT") return "bg-success/15 text-success";
  if (level === "BEFRIEDIGEND" || level === "AUSREICHEND") return "bg-accent-blue/15 text-accent-blue";
  if (level === "NICHT_BESTANDEN") return "bg-danger/15 text-danger";
  return "bg-surface-hover text-text-muted";
}
