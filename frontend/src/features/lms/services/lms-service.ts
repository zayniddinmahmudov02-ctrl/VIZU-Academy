import { api } from "@/lib/api";

import type { CompetencyKind, LmsLesson, LmsLevel, LmsLevels, LmsVisitResult, WegResult } from "../types";

/** VIZU LMS student API (backend: app/api/lms/router.py). Lesson content
 * itself keeps coming from the existing lesson-skills / videos / vocabulary
 * / grammar / writing / speaking services. */

export function getLmsLevels(): Promise<LmsLevels> {
  return api<LmsLevels>("/api/v1/lms/levels");
}

export function getLmsLevel(level: string): Promise<LmsLevel> {
  return api<LmsLevel>(`/api/v1/lms/levels/${encodeURIComponent(level)}`);
}

export function getLmsLesson(lessonId: string): Promise<LmsLesson> {
  return api<LmsLesson>(`/api/v1/lms/lessons/${lessonId}`);
}

export function visitCompetency(lessonId: string, kind: CompetencyKind): Promise<LmsVisitResult> {
  return api<LmsVisitResult>(`/api/v1/lms/lessons/${lessonId}/competencies/${kind}/visit`, { method: "POST" });
}

/** Mein-Weg "Natijalar": the server-computed 100-point result of a lesson. */
export function getWegResult(lessonId: string): Promise<WegResult> {
  return api<WegResult>(`/api/v1/lms/lessons/${lessonId}/weg/result`);
}

export function saveWegFeedback(lessonId: string, body: { stars: number | null; comment: string; send: boolean }) {
  return api<{ feedback: WegResult["feedback"]; notified: { teachers: number; telegram: number } | null }>(`/api/v1/lms/lessons/${lessonId}/weg/feedback`, {
    method: "PUT",
    body: JSON.stringify(body),
  });
}

/** After "Yuborish" of a Schreiben / Sprechen answer: tells the teachers (the server checks that an answer exists). */
export function notifyWegTeacher(lessonId: string, kind: "schreiben" | "sprechen") {
  return api<{ notified: { teachers: number; telegram: number } }>(`/api/v1/lms/lessons/${lessonId}/weg/notify`, {
    method: "POST",
    body: JSON.stringify({ kind }),
  });
}
