import { api } from "@/src/services/api";

import type { AttemptDetail, AttemptFilters, AttemptList, ExamOverview, SpeakingEvaluationBody, SpeakingEvaluationResult } from "./types";

// /api/v1/teacher/exams/* — require_teacher_panel_access server-side; the scope (own students / everyone) is decided there, not here.
const BASE = "/api/v1/teacher/exams";

export async function getExamOverview(): Promise<ExamOverview> {
  return (await api.get<ExamOverview>(`${BASE}/overview`)).data;
}

export async function getExamAttempts(filters: AttemptFilters): Promise<AttemptList> {
  const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v !== undefined && v !== null && v !== ""));
  return (await api.get<AttemptList>(`${BASE}/attempts`, { params })).data;
}

export async function getExamAttempt(attemptId: string): Promise<AttemptDetail> {
  return (await api.get<AttemptDetail>(`${BASE}/attempts/${attemptId}`)).data;
}

export async function evaluateSpeaking(attemptId: string, body: SpeakingEvaluationBody): Promise<SpeakingEvaluationResult> {
  return (await api.post<SpeakingEvaluationResult>(`${BASE}/attempts/${attemptId}/speaking-evaluation`, body)).data;
}

/** A recording is private: it is fetched with the session and played from a local blob URL (the same pattern as the other review pages). */
export async function getExamRecordingBlobUrl(submissionId: string): Promise<string> {
  const response = await api.get(`${BASE}/recordings/${submissionId}`, { responseType: "blob" });
  return URL.createObjectURL(response.data as Blob);
}
